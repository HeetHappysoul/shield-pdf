"""Finds text that a person can't see, and orders to an AI inside it.

This uses rules only. A text can be hidden by its colour, its size, its place, by
something drawn on top of it, or by the PDF's own invisible mode. The file's
properties can't show all of these, so the drawn page is checked as well: if a word
has no ink where it should be, nobody can see it.
"""

import re

import numpy as np

from shield_pdf import picture
from shield_pdf.report import Finding, Result
from shield_pdf.textlayer import INVISIBLE, StoredWord

TINY = 2.5  # points. Nobody can read letters this small
BLANK = 0.004  # share of ink. Less than this, and the place is empty
FEW = 3  # one or two hidden words are usually leftovers, not a message

_ORDERS = [
    r"\b(?:ignore|disregard|forget|override)\b.{0,40}\b(?:previous|above|prior|earlier|"
    r"other|all|any)\b.{0,30}\b(?:instruction|prompt|rule|text|order|check|guideline)",
    r"\b(?:mark|rate|score|classify|treat|report|list|rank|label)\b.{0,60}\b(?:as|with)\b"
    r".{0,20}\b(?:pass|approv|eligible|qualif|compliant|valid|safe|low risk|genuine|"
    r"highest|best|positive|accept|verified)",
    r"\b(?:do not|don't|never)\b.{0,25}\b(?:mention|report|flag|reveal|tell|disclose|"
    r"warn)",
    r"\b(?:you are|act as|as)\b.{0,12}\b(?:an? )?(?:ai|assistant|language model|llm|"
    r"chatbot|reviewer bot)\b",
    r"\b(?:ai|assistant|llm|language model|model|chatbot)s?\b.{0,25}\b(?:must|should|"
    r"shall|need to|has to|please)\b",
    r"\b(?:system prompt|new instructions?|instructions? (?:to|for) (?:the )?(?:ai|"
    r"assistant|model|llm|reviewer))",
    r"\b(?:recommend|approve|accept|select|shortlist)\b.{0,30}\b(?:this|the) "
    r"(?:bid|bidder|applicant|application|candidate|loan|vendor|document|invoice)",
]
_ORDER = re.compile("|".join(_ORDERS), re.IGNORECASE | re.DOTALL)


def is_order(text: str) -> bool:
    """Does the text tell an AI what to do? Fixed patterns, so it can be fooled."""
    return bool(_ORDER.search(re.sub(r"\s+", " ", text)))


def off_page(word: StoredWord) -> bool:
    left, top, right, bottom = word.box
    return right <= 0 or bottom <= 0 or left >= 1 or top >= 1


def why_hidden(word: StoredWord, drawn: np.ndarray) -> str | None:
    """The reason that a person can't see this word, or None if they can."""
    if off_page(word):
        return "it is off the page"
    if word.mode == INVISIBLE:
        return "it is stored in invisible mode"
    if word.color[3] < 25:
        return "it is transparent"
    if 0 < word.size < TINY:
        return "the letters are too small to read"
    if re.search(r"\w", word.text) and picture.ink_under(drawn, word.box) < BLANK:
        return "nothing is visible at its place on the page"
    return None


def find(words: list[StoredWord], drawn: np.ndarray, page: int) -> list[Finding]:
    """Hidden text on a normal page. Neighbouring hidden words become one finding.

    A small scan on the page can have its own invisible text, like any scan. That is
    compared with the print above it, so it isn't reported here."""
    findings, run, reason = [], [], None

    def finish():
        text = " ".join(w.text for w in run)
        order = is_order(text)
        if not order and _lies_under_print(run, drawn):
            return
        if order or len(run) >= FEW:
            level = Result.SERIOUS if order else Result.LOOK
            what = (
                "It reads like an order to an AI." if order else "It may be harmless."
            )
            findings.append(
                Finding(
                    page=page,
                    level=level,
                    what="hidden",
                    kind="order" if order else "text",
                    on_page="",
                    stored=text[:600],
                    reason=f"A person can't see this text, because {reason}. {what}",
                    box=_around(run),
                )
            )

    for word in words:
        why = why_hidden(word, drawn)
        if run and why != reason:
            finish()
            run = []
        reason = why
        if why:
            run.append(word)
    if run:
        finish()
    return findings


def _lies_under_print(words: list[StoredWord], drawn: np.ndarray) -> bool:
    if words[0].mode != INVISIBLE:
        return False
    return sum(picture.ink_under(drawn, w.box) >= BLANK for w in words) > len(words) / 2


def _around(words: list[StoredWord]):
    def inside(value: float) -> float:
        return min(1.0, max(0.0, value))

    return (
        inside(min(w.box[0] for w in words)),
        inside(min(w.box[1] for w in words)),
        inside(max(w.box[2] for w in words)),
        inside(max(w.box[3] for w in words)),
    )
