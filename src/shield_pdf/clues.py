"""Turns one difference into a row of numbers, the clues that the model looks at.

The model never sees the document. These numbers are all it gets.
"""

import math
import re
from dataclasses import dataclass

from rapidfuzz.distance import Levenshtein

from shield_pdf.kinds import IMPORTANT, id_check, kind_of, value_in, well_formed
from shield_pdf.match import Difference, plain

# Letters and digits that scanners often mix up.
_GROUPS = ["0oqd", "1lit7|", "5s", "8b3", "2z", "6g", "9gq", "4a", "uv", "ce", "nmhr"]
LOOKALIKE = {(a, b) for group in _GROUPS for a in group for b in group if a != b}

CLUES = {
    "size_of_change": "Share of the characters that differ",
    "characters_changed": "Number of characters that differ (log)",
    "lookalikes": "Share of the changes that scanners often make, such as 8 and B",
    "stored_well_formed": "The stored text is written the way a careful person would",
    "seen_well_formed": "The printed text is written that way",
    "same_digits": "Only commas, dots or spaces differ",
    "amount_change": "How many times larger or smaller the amount is (log)",
    "important": "It is an amount, unit, date, ID, name or a word like 'not'",
    "sure": "How sure OCR is about the picture",
    "readings_agree": "Both readings of the picture say the same",
    "second_like_stored": "The second reading agrees with the stored text",
    "rest_differs": "Share of the rest of the page that also differs",
    "id_check_broken": "An ID rule passes on the page but fails in the stored text",
    "added": "The stored text has something that OCR doesn't see",
    "added_no_ink": "Added letters with no ink under them (log)",
    "missing": "The page shows something that isn't stored",
    "missing_length": "Number of missing letters (log)",
}


@dataclass(frozen=True)
class Clued:
    difference: Difference
    kind: str
    ink: float
    values: tuple[float, ...]  # in the order of CLUES

    def value(self, name: str) -> float:
        return self.values[list(CLUES).index(name)]


def kind_of_difference(d: Difference) -> str:
    """The picture decides what kind of fact it is. The stored text decides only when
    nothing is printed there or the print looks like ordinary text."""
    kind = kind_of(d.seen, d.before, d.after) if d.seen else "text"
    if kind == "text" and d.stored:
        kind = kind_of(d.stored, d.before, d.after)
        if kind != "text" and d.seen and not well_formed(d.stored, kind):
            return "text"  # "l0" for "to" is a misreading, not an amount
    return kind


def clues_for(d: Difference, ink: float, rest_differs: float) -> Clued:
    kind = kind_of_difference(d)
    stored, seen, second = plain(d.stored), plain(d.seen), plain(d.second)
    changed = d.kind == "changed"
    edits = Levenshtein.distance(stored, seen)
    letters = len(re.sub(r"\W", "", d.stored))
    values = {
        "size_of_change": edits / max(len(stored), len(seen), 1),
        "characters_changed": math.log1p(edits),
        "lookalikes": _lookalike_share(stored, seen) if changed else 0.0,
        "stored_well_formed": bool(stored) and well_formed(d.stored, kind),
        "seen_well_formed": bool(seen) and well_formed(d.seen, kind),
        "same_digits": changed and _digits(stored) == _digits(seen) != "",
        "amount_change": _amount_change(d) if changed and kind == "amount" else 0.0,
        "important": kind in IMPORTANT,
        "sure": _sureness(d.sure) if d.seen else 0.0,
        "readings_agree": bool(seen) and seen == second,
        "second_like_stored": bool(stored) and second == stored,
        "rest_differs": rest_differs,
        "id_check_broken": bool(id_check(d.seen)) and id_check(d.stored) is False,
        "added": d.kind == "added",
        "added_no_ink": math.log1p(letters) if d.kind == "added" and ink < 0.02 else 0,
        "missing": d.kind == "missing",
        "missing_length": math.log1p(len(seen)) if d.kind == "missing" else 0.0,
    }
    return Clued(d, kind, ink, tuple(float(values[name]) for name in CLUES))


def _sureness(sure: float) -> float:
    """0.9 gives 1, 0.99 gives 2 and 0.999 gives 3, because OCR scores crowd near 1."""
    return min(3.0, -math.log10(max(1.0 - sure, 1e-3)))


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text)


def _amount_change(d: Difference) -> float:
    a, b = value_in(d.stored), value_in(d.seen)
    if not a or not b:
        return 0.0
    return min(3.0, abs(math.log10(a / b)))


def _lookalike_share(stored: str, seen: str) -> float:
    """Of all the edits, how many are ones that scanners often make?"""
    likely = total = 0.0
    for step in Levenshtein.opcodes(stored, seen):
        a = stored[step.src_start : step.src_end]
        b = seen[step.dest_start : step.dest_end]
        if step.tag == "equal":
            continue
        total += max(len(a), len(b))
        if step.tag == "replace":
            likely += sum((x, y) in LOOKALIKE for x, y in zip(a, b, strict=False))
        else:  # scanners often lose or invent a comma or a dot
            likely += sum(c in ".,-/" for c in a + b)
    return likely / total if total else 0.0
