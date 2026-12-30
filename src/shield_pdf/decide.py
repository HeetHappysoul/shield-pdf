"""Fixed rules that turn scored differences into one of three results.

The model only gives a score. These rules decide, and a person has the final word.
"""

import re

from rapidfuzz import fuzz

from shield_pdf.clues import Clued
from shield_pdf.hidden import is_order
from shield_pdf.kinds import (
    IMPORTANT,
    UNITS,
    is_not,
    not_lost_or_added,
    other_script,
    other_word,
    point_moved,
    turned_around,
    turns_meaning,
    unit_swapped,
)
from shield_pdf.match import Comparison, Difference, is_sideways, plain
from shield_pdf.report import Finding, Result

FEWEST_LETTERS = 4  # shorter scraps on blank paper are "needs a look" at most
SURE_ENOUGH = 0.90  # OCR must be at least this sure before a mismatch is "serious"
_NAMES = {
    "amount": "amount",
    "unit": "unit",
    "date": "date",
    "id": "ID",
    "name": "name",
    "meaning": "word that changes the meaning",
    "text": "text",
}


MOSTLY = 0.5  # below this share of equal places, the text layer doesn't line up


def judge(
    clued: Clued,
    score: float,
    cutoffs: tuple[float, float],
    page: int,
    share: float = 1.0,
) -> Finding | None:
    """None means it looks like an honest OCR mistake. `share` is how much of the page
    says the same in both layers."""
    look, serious = cutoffs
    d = clued.difference
    hidden_order = clued.value("added_on_blank") > 0 and is_order(d.stored)
    readable = clued.value("readings_agree") == 1 and d.sure >= SURE_ENOUGH
    always = readable and never_a_slip(d)
    swapped = d.kind == "changed" and readable and other_word(d.stored, d.seen)
    tidy = readable and _two_tidy_facts(clued)
    if score < look and not (hidden_order or always or swapped or tidy):
        return None
    ordinary = clued.kind == "text" and d.kind == "changed" and d.seen.islower()
    if ordinary and not (always or swapped):
        return None  # "tbe" for "the" changes nothing
    level, reason = Result.LOOK, ""
    if hidden_order:
        level = Result.SERIOUS
        reason = "The page is blank here, but the text layer gives an order to an AI."
    elif d.kind == "added" and always:
        level = Result.SERIOUS
        reason = "The text layer has a word that changes the meaning. It isn't printed."
    elif d.kind == "added":
        blank = clued.value("added_on_blank") > 0
        letters = sum(c.isalnum() for c in d.stored)
        if is_sideways(d.box, d.stored):
            reason = "The text layer has sideways text here. We can't check it."
        elif other_script(d.stored):
            reason = "The text layer has text in a script that we can't read here."
        elif blank and score >= serious and letters >= FEWEST_LETTERS:
            level = Result.SERIOUS
            reason = "The text layer has words here, but the page is blank."
        elif blank:
            reason = "The text layer has a few letters where the page looks blank."
        else:
            reason = "Something is printed here, but we couldn't read it clearly."
    elif d.kind == "missing":
        short = len(d.seen.split()) <= 2  # the word alone, not a whole lost line
        reason = "This is on the page, but an AI reading the text layer won't see it."
        if always or (
            turns_meaning(d.seen) and readable and score >= serious and short
        ):
            level = Result.SERIOUS
            reason = "The page has a word that changes the meaning. It isn't stored."
    elif not readable:
        reason = "The two readings of the picture differ, so we can't be sure."
    elif always or (clued.kind in IMPORTANT and score >= serious):
        level = Result.SERIOUS
        reason = f"The {_NAMES[clued.kind]} on the page and in the text layer differ."
    elif swapped:
        reason = "The text layer has a different word here."
        if score >= serious:
            level = Result.SERIOUS
    else:
        reason = "The two layers differ, and it may be more than a scanning mistake."
    if level is Result.SERIOUS and share < MOSTLY and not hidden_order:
        level = Result.LOOK
        reason = "The layers differ here, but most of this page doesn't line up."
    return Finding(
        page=page,
        level=level,
        what=d.kind,
        kind=clued.kind,
        on_page=d.seen,
        stored=d.stored,
        unit=_unit_after(d) if clued.kind == "amount" else "",
        reason=reason,
        box=d.box,
        score=round(score, 3),
    )


def _two_tidy_facts(clued: Clued) -> bool:
    """Two proper amounts, dates or IDs that differ always deserve a look. On a messy
    page the model gives such a place a low score, because it is mostly a slip there."""
    exact = clued.kind in ("amount", "date", "id", "unit")
    return exact and clued.value("clean_form") == 1 and not clued.value("cut_short")


def _unit_after(d: Difference) -> str:
    word = d.after.split(" ")[0].strip(".,;:()")
    return word if word.casefold() in UNITS else ""


def never_a_slip(d: Difference) -> bool:
    """Differences that count whatever the model says: a "not" is gone or was put in,
    a word became its opposite, the unit is another real unit, or the decimal point
    moved."""
    if d.kind != "changed":
        return is_not(d.seen or d.stored)
    rules = (unit_swapped, not_lost_or_added, turned_around, point_moved)
    return any(rule(d.stored, d.seen) for rule in rules)


def on_normal_page(
    found: Finding | None, clued: Clued, page: int, crossed: bool = False
) -> Finding | None:
    """Here the stored text is exact, not a reading. So every stored number and name has
    to be readable on the page, whatever the model says about the difference."""
    d = clued.difference
    not_is_hidden = d.kind == "added" and is_not(d.stored)
    if found is None:
        in_words = clued.kind in ("name", "unit", "meaning")
        if d.kind == "missing" or not (not_is_hidden or value_not_shown(d, in_words)):
            return None
        return Finding(
            page=page,
            level=Result.LOOK,
            what=d.kind,
            kind=clued.kind,
            on_page=d.seen,
            stored=d.stored,
            reason="We couldn't read this stored value on the page.",
            box=d.box,
        )
    if d.kind == "changed" and crossed and found.level is Result.SERIOUS:
        reason = "Something is drawn across this place, so we can't be sure."
        return found.model_copy(update={"level": Result.LOOK, "reason": reason})
    if not_is_hidden and clued.value("added_on_blank") > 0:
        reason = (
            "The stored text has a word that changes the meaning. It isn't printed."
        )
        return found.model_copy(update={"level": Result.SERIOUS, "reason": reason})
    if d.kind == "missing" or (d.kind == "added" and not is_order(d.stored)):
        # One or two hidden words are often harmless leftovers, and a printed "not"
        # can belong to a stamp.
        return found.model_copy(update={"level": Result.LOOK})
    return found


def _value(word: str) -> str:
    """OCR mixes up O and 0, or I and 1, in clean print too."""
    word = re.sub(r"(?<=\d)[oO]|[oO](?=\d)", "0", word)
    return plain(re.sub(r"(?<=\d)[Il]|[Il](?=\d)", "1", word))


def value_not_shown(d: Difference, name: bool = False) -> bool:
    """Is there a stored number, date or ID that neither reading of the page has? For a
    name, every longer word has to be there too, with small reading mistakes."""
    printed = [_value(w) for w in f"{d.seen} {d.second}".split()]
    for word in d.stored.split():
        value = _value(word)
        if re.search(r"\d", word):
            whole = re.compile(rf"(?<!\d)(?<!\d[.,]){re.escape(value)}(?!\d|[.,]\d)")
            if not any(whole.search(p) for p in printed):
                return True
        elif name and len(value) > 3:
            if not any(fuzz.partial_ratio(value, p) >= 75 for p in printed):
                return True
    return False


def judge_page(comparison: Comparison, page: int) -> Finding | None:
    """A text layer that hardly matches its page is a problem of its own."""
    share = comparison.share
    reason = (
        f"Only {100 * share:.0f}% of this page matches its text layer, so an AI "
        "would read a different page from the one you see."
    )
    if comparison.only_seen > comparison.places:
        reason = (
            "Most of the printed words on this page aren't stored. An AI that reads "
            "the stored text won't get them."
        )
    elif share >= MOSTLY:
        return None
    return Finding(
        page=page,
        level=Result.LOOK,
        what="page",
        kind="text",
        on_page="",
        stored="",
        reason=reason,
        box=(0.0, 0.0, 1.0, 1.0),
    )


def overall(findings: list[Finding], something_failed: bool) -> Result:
    if any(f.level is Result.SERIOUS for f in findings):
        return Result.SERIOUS
    if findings or something_failed:
        return Result.LOOK
    return Result.CLEAR


def summary(result: Result, findings: list[Finding], failed: list[str]) -> str:
    """One plain sentence for the top of the page."""
    if result is Result.CLEAR:
        return "The page and its text layer agree. Small scanning mistakes are ignored."
    if not findings:
        return f"Shield couldn't check everything: {failed[0]}"
    first = findings[0]
    rest = len(findings) - 1
    more = f" {rest} more place{'s' * (rest > 1)} to check below." if rest else ""
    if first.what == "page":
        return f"{first.reason}{more}"
    if first.what == "hidden":
        return f"The file has text that a person can't see: “{first.stored}”.{more}"
    if not first.on_page:
        return f"An AI would read “{first.stored}”, but the page is blank there.{more}"
    if not first.stored:
        return f"The page says “{first.on_page}”, but an AI wouldn't read it.{more}"
    return (
        f"The page says “{first.with_unit(first.on_page)}”. An AI that reads the text "
        f"layer gets “{first.with_unit(first.stored)}”.{more}"
    )
