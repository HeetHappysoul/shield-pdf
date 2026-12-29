"""How often do scanners read one digit as another? Reading 1 as 4 is common and
reading 5 as 1 is rare. The counts come from honest scans only, never from changes.
"""

import json
import math
from collections import Counter
from collections.abc import Iterable, Mapping
from functools import cache
from pathlib import Path

from rapidfuzz.distance import Levenshtein

SLIPS_FILE = Path(__file__).with_name("slips.json")
_PAIRS = 90  # ten digits, each read as one of nine others
_FLOOR = 0.5  # a slip that was never seen can still happen


def digit_swaps(stored: str, seen: str) -> list[tuple[str, str]] | None:
    """(printed, stored) for each swapped digit. None if anything else differs."""
    swaps: list[tuple[str, str]] = []
    for step in Levenshtein.opcodes(stored, seen):
        if step.tag == "equal":
            continue
        got = stored[step.src_start : step.src_end]
        real = seen[step.dest_start : step.dest_end]
        if step.tag != "replace" or len(got) != len(real):
            return None
        if not (got + real).isdigit():
            return None
        swaps += zip(real, got, strict=True)
    return swaps or None


def usual(stored: str, seen: str) -> float:
    """Above 0: scanners make this slip more often than an average one. Below 0: less
    often. It is 0 if anything but digits differs."""
    return how_usual(digit_swaps(stored, seen), load())


def how_usual(
    swaps: list[tuple[str, str]] | None, counts: Mapping[str, float]
) -> float:
    """The log of "how much more common than average", for these swaps together."""
    if not swaps:
        return 0.0
    total = sum(counts.values()) + _FLOOR * _PAIRS
    ratios = [(counts.get(a + b, 0) + _FLOOR) / total * _PAIRS for a, b in swaps]
    return sum(math.log(r) for r in ratios) / len(ratios)


def count(many: Iterable[list[tuple[str, str]] | None]) -> dict[str, float]:
    """Counts the slips in honest scans."""
    found: Counter = Counter()
    for swaps in many:
        if swaps and len(swaps) <= 2:  # more is a broken reading, not a slip
            found.update(real + got for real, got in swaps)
    return dict(sorted(found.items(), key=lambda item: (-item[1], item[0])))


@cache
def load(path: Path = SLIPS_FILE) -> dict[str, float]:
    return json.loads(path.read_text(encoding="utf-8"))["printed then stored"]


def save(counts: Mapping[str, float], about: str) -> None:
    data = {"about": about, "printed then stored": dict(counts)}
    text = json.dumps(data, indent=1) + "\n"
    SLIPS_FILE.write_text(text, encoding="utf-8", newline="\n")
    load.cache_clear()
