"""Runs Shield on real public scans and counts false alarms.

    python -m shield_pdf false-alarms fresh

We don't know for certain that these files are clean, so every flag has to be looked
at on the page. The pictures for that are written to var/review, and the verdicts are
kept in data/real_scan_verdicts_<set>.csv.
"""

import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from shield_pdf import decide, match, picture, scan, scoring, textlayer
from shield_pdf.lab import real_scans
from shield_pdf.lab.examples import readings
from shield_pdf.lab.scores import show
from shield_pdf.opening import open_pdf
from shield_pdf.report import Finding, Result

REVIEW = Path("var/review")


def pages_of(one: dict) -> list[dict]:
    """Every difference on the chosen pages of one file, with its clues."""
    os.environ.setdefault("SHIELD_THREADS", "2")
    path = real_scans.FOLDER / f"{one['id']}.pdf"
    pages = []
    with open_pdf(path, most_pages=2000) as document:
        for number in map(int, one["pages"].split()):
            page = document[number - 1]
            words = textlayer.stored_words(page)
            first, second, drawn = readings(page)
            clued, comparison = scan.clue_up(match.compare(words, first, second), drawn)
            pages.append(
                {
                    "id": one["id"],
                    "source": one["source"],
                    "page": number,
                    "clued": clued,
                    "comparison": comparison,
                }
            )
    return pages


def collect(which: str, workers: int = 6) -> list[dict]:
    chosen = [one for one in real_scans.load() if one["set"] == which]
    with ProcessPoolExecutor(workers) as pool:
        return [page for pages in pool.map(pages_of, chosen) for page in pages]


def judge(pages: list[dict], scorer: scoring.Scorer) -> list[dict]:
    """One row per page, with its findings."""
    rows = []
    for page in pages:
        found = [
            decide.judge(
                clued, score, scorer.cutoffs, page["page"], page["comparison"].share
            )
            for clued, score in zip(
                page["clued"], scorer.score_many(page["clued"]), strict=True
            )
        ]
        found.append(decide.judge_page(page["comparison"], page["page"]))
        kept = [f for f in found if f]
        rows.append({**page, "findings": kept, "result": decide.overall(kept, False)})
    return rows


def crop(one: str, page_number: int, found: Finding, path: Path) -> None:
    """Save the part of the page around a finding, to look at it."""
    with open_pdf(real_scans.FOLDER / f"{one}.pdf", most_pages=2000) as document:
        drawn = picture.draw(document[page_number - 1], 2000)
    height, width = drawn.shape[:2]
    left, top, right, bottom = found.box
    x0, x1 = max(0, int(left * width) - 160), min(width, int(right * width) + 160)
    y0, y1 = max(0, int(top * height) - 40), min(height, int(bottom * height) + 40)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(drawn[y0:y1, x0:x1, ::-1]).save(path)


def summarise(rows: list[dict]) -> dict:
    files = sorted({r["id"] for r in rows})
    worst = {
        one: [r["result"] for r in rows if r["id"] == one] for one in files
    }  # a file is as bad as its worst page

    def count(level: Result, items) -> tuple[int, int]:
        items = list(items)
        return sum(level is i for i in items), len(items)

    per_file = [
        Result.SERIOUS
        if Result.SERIOUS in seen
        else Result.LOOK
        if Result.LOOK in seen
        else Result.CLEAR
        for seen in worst.values()
    ]
    pages = [r["result"] for r in rows]
    return {
        "files marked serious": count(Result.SERIOUS, per_file),
        "files that need a look": count(Result.LOOK, per_file),
        "pages marked serious": count(Result.SERIOUS, pages),
        "pages that need a look": count(Result.LOOK, pages),
        "places compared": sum(r["comparison"].places for r in rows),
        "places that differ": sum(
            r["comparison"].places - r["comparison"].same for r in rows
        ),
        "places marked serious": sum(
            f.level is Result.SERIOUS for r in rows for f in r["findings"]
        ),
    }


def run(which: str) -> None:
    file_of_verdicts = Path(f"data/real_scan_verdicts_{which}.csv")
    rows = judge(collect(which), scoring.load())
    summary = summarise(rows)
    print("Real scans with someone else's text layer:")
    for name, value in summary.items():
        print(f"  {name:<26}{show(*value) if isinstance(value, tuple) else value}")
    serious = [(r, f) for r in rows for f in r["findings"] if f.level is Result.SERIOUS]
    verdicts = {}
    if file_of_verdicts.exists():
        with file_of_verdicts.open(encoding="utf-8", newline="") as file:
            verdicts = {(v["file"], v["flag"]): v for v in csv.DictReader(file)}
    lines = []
    for number, (row, found) in enumerate(serious):
        flag = f"p{row['page']}-{number}"
        crop(row["id"], row["page"], found, REVIEW / which / f"{row['id']}-{flag}.png")
        old = verdicts.get((row["id"], flag), {})
        lines.append(
            {
                "file": row["id"],
                "flag": flag,
                "kind": found.kind,
                "stored": found.stored,
                "seen": found.on_page,
                "printed": old.get("printed", ""),
                "cause": old.get("cause", ""),
                "checked by": old.get("checked by", ""),
            }
        )
    if lines:
        with file_of_verdicts.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, list(lines[0]))
            writer.writeheader()
            writer.writerows(lines)
    Path(f"results/real_scans_{which}.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
