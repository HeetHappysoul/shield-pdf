"""Finds and downloads public scans that already have a text layer.

    python -m shield_pdf real-scans          downloads the files in the list again

Only the list is published: web address, file hash and the pages we checked. The files
stay on this computer.
"""

import csv
import hashlib
import json
import random
import shutil
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from shield_pdf import textlayer
from shield_pdf.opening import CannotCheck, open_pdf

LIST = Path("data/real_scans.csv")
FOLDER = Path("var/real")
COLUMNS = ["id", "set", "source", "title", "url", "sha256", "pages"]
# The sets, in the order they were used:
#   practice  25 files looked at while building
#   first     100 files. Shield was fixed after we saw its mistakes here
#   fresh     100 files collected after those fixes, for the number we publish
SETS = ("practice", "first", "fresh")
FRESH = {"World Bank": 48, "Gazette": 28, "Annual report": 24}
_ONE_AT_A_TIME = Lock()  # PDFium must not be used by two threads at once
_LARGEST = 12 * 2**20
_AGENT = {"User-Agent": "Mozilla/5.0 (compatible; research script)"}


def _get(url: str, limit: int | None = None, tries: int = 3) -> bytes:
    for left in range(tries - 1, -1, -1):
        try:
            return _get_once(url, limit)
        except OSError:  # busy servers often answer the second time
            if not left:
                raise
            time.sleep(3)
    raise OSError(url)


def _get_once(url: str, limit: int | None) -> bytes:
    request = urllib.request.Request(url, headers=_AGENT)
    with urllib.request.urlopen(request, timeout=60) as answer:
        size = int(answer.headers.get("Content-Length") or 0)
        if limit and size > limit:
            raise ValueError("too large")
        data = answer.read(limit + 1 if limit else -1)
    if limit and len(data) > limit:
        raise ValueError("too large")
    return data


def world_bank(rng: random.Random) -> list[dict]:
    """Project papers about India from 1975 to 1995."""
    found = []
    for year in range(1975, 1996):
        query = urllib.parse.urlencode(
            {
                "format": "json",
                "rows": 40,
                "countrycode_exact": "IN",
                "lang_exact": "English",
                "strdate": f"{year}-01-01",
                "enddate": f"{year}-12-31",
                "fl": "docdt,docty,display_title,pdfurl",
            }
        )
        data = json.loads(_get(f"https://search.worldbank.org/api/v3/wds?{query}"))
        for item in data["documents"].values():
            if item.get("pdfurl"):
                title = f"{item.get('display_title', '')} ({year})"
                url = item["pdfurl"].replace("http://", "https://")
                found.append({"source": "World Bank", "title": title, "url": url})
    rng.shuffle(found)
    return found


def archive(rng: random.Random, query: str, source: str, pages=(1, 4)) -> list[dict]:
    """Items from the Internet Archive that have a PDF with text."""
    found = []
    for page in range(*pages):
        address = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
            {
                "q": f'{query} AND mediatype:texts AND format:"Text PDF"',
                "fl[]": "identifier,title",
                "rows": 100,
                "page": page,
                "output": "json",
            }
        )
        for item in json.loads(_get(address))["response"]["docs"]:
            name = item["identifier"]
            title = str(item.get("title", name))
            found.append({"source": source, "title": title, "item": name})
    rng.shuffle(found)
    return found


def _archive_url(item: str) -> str:
    files = json.loads(_get(f"https://archive.org/metadata/{item}"))["files"]
    good = [f for f in files if f.get("format") == "Text PDF"]
    small = [f for f in good if int(f.get("size", 0)) < _LARGEST]
    if not small:
        raise ValueError("no small PDF")
    return f"https://archive.org/download/{item}/{urllib.parse.quote(small[0]['name'])}"


def good_pages(path: Path, rng: random.Random, most: int = 2) -> list[int]:
    """Up to two pages that are scans with at least 60 stored words and 8 numbers."""
    good = []
    with _ONE_AT_A_TIME, open_pdf(path, most_pages=2000) as document:
        order = list(range(len(document)))
        rng.shuffle(order)
        for number in order[:25]:
            page = document[number]
            words = textlayer.stored_words(page)
            numbers = sum(any(c.isdigit() for c in w.text) for w in words)
            if len(words) < 60 or len(words) > 900 or numbers < 8:
                continue
            if textlayer.page_kind(page, words) == "scan-with-text":
                good.append(number + 1)
            if len(good) == most:
                break
    return sorted(good)


def collect(name: str, wanted_from: dict[str, int], seed: int) -> list[dict]:
    """Add a set. The files are chosen by chance, following fixed rules, and no file
    can be in two sets."""
    rng = random.Random(seed)
    before = load() if LIST.exists() else []
    gazettes = "collection:gazetteofindia AND year:[1950 TO 2010]"
    reports = "title:(annual report) AND india"
    places = [
        world_bank(rng),
        archive(rng, gazettes, "Gazette", pages=(1, 12)),
        archive(rng, reports, "Annual report"),
    ]
    rows, known = [], {one["sha256"] for one in before}
    for candidates in places:
        wanted = wanted_from.get(candidates[0]["source"], 0)
        if not wanted:
            continue
        kept: list[dict] = []
        with ThreadPoolExecutor(4) as pool:
            for start in range(0, len(candidates), 12):
                part = candidates[start : start + 12]
                for one in pool.map(_fetch, part):
                    if one and one["sha256"] not in known:  # some are listed twice
                        known.add(one["sha256"])
                        kept.append(one)
                if len(kept) >= wanted:
                    break
        print(candidates[0]["source"], len(kept[:wanted]), "files", flush=True)
        rows += kept[:wanted]
    rng.shuffle(rows)
    for at, one in enumerate(rows, start=len(before)):
        one["id"], one["set"] = f"R{at:03d}", name
        old = FOLDER / f"{one['sha256'][:16]}.pdf"
        shutil.copy(old, FOLDER / f"{one['id']}.pdf")
    LIST.parent.mkdir(exist_ok=True)
    with LIST.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(before + rows)
    return rows


def _fetch(one: dict) -> dict | None:
    try:
        url = one.get("url") or _archive_url(one["item"])
        data = _get(url, _LARGEST)
        key = hashlib.sha256(data).hexdigest()
        FOLDER.mkdir(parents=True, exist_ok=True)
        path = FOLDER / f"{key[:16]}.pdf"
        path.write_bytes(data)
        pages = good_pages(path, random.Random(key))
        if not pages:
            path.unlink()
            return None
        return {**one, "url": url, "sha256": key, "pages": " ".join(map(str, pages))}
    except (OSError, ValueError, KeyError, CannotCheck):
        return None


def load() -> list[dict]:
    with LIST.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def download() -> None:
    """Get the files in the list again, and check that they haven't changed."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    for one in load():
        path = FOLDER / f"{one['id']}.pdf"
        if path.exists():
            continue
        data = _get(one["url"], _LARGEST)
        same = hashlib.sha256(data).hexdigest() == one["sha256"]
        print(one["id"], "ok" if same else "CHANGED since we checked it")
        path.write_bytes(data)
