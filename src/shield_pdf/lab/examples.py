"""Turns the test set into rows of clues with answers, ready for training.

Reading the pictures is the slow part. The honest file and its twins share a picture,
so it is read once and the reading is kept.
"""

import gzip
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from shield_pdf import match, picture, scan, textlayer
from shield_pdf.clues import Clued
from shield_pdf.opening import open_pdf

READINGS = Path(os.environ.get("SHIELD_READINGS", "var/readings"))


@dataclass(frozen=True)
class Example:
    """One difference, and whether it is the change we made."""

    clued: Clued
    file: str
    base: str
    matters: bool


@dataclass(frozen=True)
class FileRead:
    """Everything found on the page of one test file."""

    examples: list[Example]
    comparison: match.Comparison


def readings(page, keep: Path = READINGS) -> tuple[list, list, object]:
    """Both OCR readings of a page, from the disk if this picture was read before."""
    drawn = picture.draw(page, picture.SIZES[0])
    key = hashlib.sha256(drawn.tobytes()).hexdigest()[:32]
    file = keep / f"{key}.json.gz"
    if file.exists():
        saved = json.loads(gzip.decompress(file.read_bytes()))
        both = [
            [
                picture.SeenWord(w["text"], tuple(w["box"]), w["sure"], w["line"])
                for w in r
            ]
            for r in saved
        ]
    else:
        both = [picture.read(drawn), picture.read(picture.draw(page, picture.SIZES[1]))]
        keep.mkdir(parents=True, exist_ok=True)
        text = json.dumps([[asdict(w) for w in r] for r in both])
        file.write_bytes(gzip.compress(text.encode()))
    return both[0], both[1], drawn


def differences_in(path: Path) -> tuple[list[Clued], match.Comparison]:
    """The same steps as a normal scan, with kept readings. First page only."""
    with open_pdf(path) as document:
        page = document[0]
        words = textlayer.stored_words(page)
        first, second, drawn = readings(page)
        return scan.clue_up(match.compare(words, first, second), drawn)


def is_the_change(clued: Clued, change: dict | None) -> bool:
    """Does this difference sit on the change from the answer key?"""
    if not change:
        return False
    a, b = clued.difference.box, change["box"]
    wide = min(a[2], b[2]) - max(a[0], b[0])
    tall = min(a[3], b[3]) - max(a[1], b[1])
    least_wide = min(a[2] - a[0], b[2] - b[0])
    least_tall = min(a[3] - a[1], b[3] - b[1])
    if wide < 0.4 * least_wide or tall < 0.4 * least_tall:
        return False
    d = clued.difference
    if change["kind"] == "C8":
        return d.kind == "added"
    if change["kind"] == "C9" or not change["after"]:
        return d.kind == "missing"
    return d.kind != "missing"


def _one_file(folder: Path, answer: dict) -> FileRead:
    os.environ.setdefault("SHIELD_THREADS", "3")
    clued, comparison = differences_in(folder / answer["file"])
    examples = [
        Example(c, answer["file"], answer["base"], is_the_change(c, answer["change"]))
        for c in clued
    ]
    return FileRead(examples, comparison)


def _one_base(folder: Path, answers: list[dict]) -> list[FileRead]:
    return [_one_file(folder, a) for a in answers]


def collect(folder: Path, answers: list[dict], workers: int = 4) -> dict[str, FileRead]:
    """Every difference in every file. Files of the same base go to one worker."""
    groups: dict[str, list[dict]] = {}
    for answer in answers:
        groups.setdefault(answer["base"], []).append(answer)
    jobs = list(groups.values())
    with ProcessPoolExecutor(workers) as pool:
        done = pool.map(_one_base, [folder] * len(jobs), jobs, chunksize=4)
        return {
            answer["file"]: found
            for job, results in zip(jobs, done, strict=True)
            for answer, found in zip(job, results, strict=True)
        }
