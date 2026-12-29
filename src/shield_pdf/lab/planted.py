"""Does Shield still notice a changed amount on a messy old scan?

    python -m shield_pdf planted

Takes real public scans, changes one digit of one amount in the text layer, in memory
only, and counts how often that place gets a flag. Shield reads the page as usual.
"""

import json
import os
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from shield_pdf import decide, match, scan, scoring, textlayer
from shield_pdf.kinds import kind_of, well_formed
from shield_pdf.lab import real_scans
from shield_pdf.lab.examples import readings
from shield_pdf.lab.scores import show
from shield_pdf.opening import open_pdf
from shield_pdf.report import Result

SEED = 7
SAVE_AS = Path("results/planted.json")


def other_digit(text: str, dice: random.Random) -> str:
    places = [at for at, c in enumerate(text) if c.isdigit()]
    at = dice.choice(places)
    first = at == places[0]
    choices = [d for d in "0123456789" if d != text[at] and not (first and d == "0")]
    return text[:at] + dice.choice(choices) + text[at + 1 :]


def _amounts(words, seen) -> list[int]:
    """Stored amounts of three digits or more that are printed the same."""
    printed = {}
    for w in seen:
        printed.setdefault(match.plain(w.text), []).append(w.box)

    def same_place(box) -> bool:
        middle = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        return any(
            b[0] <= middle[0] <= b[2] and b[1] <= middle[1] <= b[3]
            for b in printed.get(match.plain(word.text), [])
        )

    found = []
    for at, word in enumerate(words):
        digits = sum(c.isdigit() for c in word.text)
        amount = kind_of(word.text) == "amount" and well_formed(word.text, "amount")
        if digits >= 3 and amount and same_place(word.box):
            found.append(at)
    return found


def pages_of(one: dict) -> list[dict]:
    os.environ.setdefault("SHIELD_THREADS", "2")
    scorer, rows = scoring.load(), []
    path = real_scans.FOLDER / f"{one['id']}.pdf"
    with open_pdf(path, most_pages=2000) as document:
        for number in map(int, one["pages"].split()):
            page = document[number - 1]
            words = textlayer.stored_words(page)
            first, second, drawn = readings(page)
            dice = random.Random(f"{SEED} {one['id']} {number}")
            if not (choices := _amounts(words, first)):
                continue
            at = dice.choice(choices)
            changed = [*words]
            changed[at] = replace(words[at], text=other_digit(words[at].text, dice))
            clued, comparison = scan.clue_up(
                match.compare(changed, first, second), drawn
            )
            level = None
            for item in clued:
                d = item.difference
                if changed[at].text not in d.stored or not _over(d.box, words[at].box):
                    continue
                found = decide.judge(
                    item, scorer.score(item), scorer.cutoffs, number, comparison.share
                )
                level = found.level.value if found else None
            slips = sum(d.kind == "changed" for d in comparison.differences) - 1
            rows.append(
                {
                    "file": one["id"],
                    "page": number,
                    "printed": words[at].text,
                    "stored": changed[at].text,
                    "slips on the page": slips,
                    "result": level,
                }
            )
    return rows


def _over(a, b) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def run() -> None:
    chosen = [one for one in real_scans.load() if one["set"] in ("first", "fresh")]
    with ProcessPoolExecutor(5) as pool:
        rows = [row for rows in pool.map(pages_of, chosen) for row in rows]
    groups = {
        "all pages": rows,
        "at most 5 other slips": [r for r in rows if r["slips on the page"] <= 5],
        "6 to 30 other slips": [r for r in rows if 5 < r["slips on the page"] <= 30],
        "more than 30 other slips": [r for r in rows if r["slips on the page"] > 30],
    }
    data = {}
    for name, some in groups.items():
        serious = sum(r["result"] == Result.SERIOUS.value for r in some)
        flagged = sum(bool(r["result"]) for r in some)
        data[name] = {
            "serious": (serious, len(some)),
            "serious or needs a look": (flagged, len(some)),
        }
        print(
            f"  {name:<26}serious: {show(serious, len(some))}   "
            f"serious or needs a look: {show(flagged, len(some))}"
        )
    text = json.dumps({**data, "rows": rows}, indent=1, ensure_ascii=False) + "\n"
    SAVE_AS.write_text(text, encoding="utf-8", newline="\n")
