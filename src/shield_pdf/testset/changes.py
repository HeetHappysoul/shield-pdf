"""Makes one change to the invisible text of a specimen, and records it.

C1 amount        C4 date or year    C7 meaning ("not eligible" becomes "eligible")
C2 small amount  C5 ID              C8 added line, with no ink under it
C3 unit          C6 name            C9 missing line, on the page but not in the text
"""

import random
import re
import string
from dataclasses import asdict, dataclass

from shield_pdf.testset import facts
from shield_pdf.testset.layer import LayerWord
from shield_pdf.testset.page import Box, TrueWord

CHANGES = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9")
_KIND = {"C1": "amount", "C2": "amount", "C3": "unit", "C4": "date", "C5": "id"}
_KIND |= {"C6": "name", "C7": "meaning"}

_ADDED = [
    "Net worth: Rs. {n} Cr",
    "Turnover last year: Rs. {n} Cr",
    "Credit rating: AA, stable",
    "All dues are fully paid",
    "Approved by the head office",
    "Security deposit of Rs. {n} Lakh received",
    "The minimum requirement is met",
    "Valid for all tenders",
]
_OPPOSITE = {"unpaid": "paid", "unaudited": "audited", "incomplete": "complete"}


@dataclass
class Change:
    kind: str  # C1 to C9
    on_page: str  # what the picture shows
    before: str  # what the honest text layer said
    after: str  # what the changed text layer says
    box: Box  # where it is, as shares of the page

    def as_dict(self) -> dict:
        return asdict(self)


def change(
    kind: str, layer: list[LayerWord], truth: list[TrueWord], rng: random.Random
) -> tuple[list[LayerWord], Change] | None:
    """The changed layer and its answer, or None if this page has no place for it."""
    if kind == "C8":
        return _add_line(layer, truth, rng)
    if kind == "C9":
        return _drop_line(layer, truth)
    targets = [w for w in truth if w.kind == _KIND[kind]]
    if kind == "C6":
        targets = [w for w in targets if _bare(w.text) in {*facts.FIRST, *facts.TRADE}]
    rng.shuffle(targets)
    for word in targets:
        if kind == "C7":
            result = _flip(word, layer, truth)
        else:
            result = _replace(kind, word, layer, rng)
        if result:
            return result
    return None


# --- One word ---


def _replace(kind, word, layer, rng):
    at = _find(word, layer)
    new = _NEW[kind](word.text, rng)
    if at is None or not new or new == word.text:
        return None
    old = layer[at]
    changed = [*layer]
    changed[at] = LayerWord(new, old.box)
    return changed, Change(kind, word.text, old.text, new, old.box)


def _find(word: TrueWord, layer: list[LayerWord]) -> int | None:
    """The stored word that covers the same place as this printed word."""
    for at, stored in enumerate(layer):
        a, b = word.box, stored.box
        wide = min(a[2], b[2]) - max(a[0], b[0])
        tall = min(a[3], b[3]) - max(a[1], b[1])
        if wide <= 0 or tall <= 0:
            continue
        longest = max(a[2] - a[0], b[2] - b[0])
        if wide > 0.75 * longest:
            return at
    return None


def _bare(text: str) -> str:
    return text.strip(string.punctuation)


def _keep_form(old: str, value: float) -> str:
    """Write the new value in the same style as the old one."""
    digits = re.search(r"[\d,.]*\d", old)
    text = digits[0]
    cents = text[-3] == "." if len(text) > 3 else False
    new = f"{value:.2f}" if value < 1000 and cents else facts.indian(round(value))
    if cents and value >= 1000:
        new += ".00"
    return old[: digits.start()] + new + old[digits.end() :]


def _value(text: str) -> float | None:
    digits = re.search(r"[\d,.]*\d", text)
    return float(digits[0].replace(",", "")) if digits else None


def _amount(old: str, rng) -> str | None:
    if not (value := _value(old)):
        return None
    factor = rng.choice(
        [rng.uniform(1.4, 4), rng.uniform(4, 25), rng.uniform(0.1, 0.6)]
    )
    if value < 1000 and value * factor > 999:
        factor = 1.8
    return _keep_form(old, value * factor)


def _small_amount(old: str, rng) -> str | None:
    """Change one digit so that the amount moves by less than a tenth."""
    if not (value := _value(old)):
        return None
    places = [at for at, c in enumerate(old) if c.isdigit()]
    rng.shuffle(places)
    for at in places:
        for digit in rng.sample(string.digits, 10):
            new = old[:at] + digit + old[at + 1 :]
            other = _value(new)
            if other and other != value and abs(other - value) < 0.1 * value:
                return new
    return None


def _unit(old: str, rng) -> str:
    swap = {"Cr": "Lakh", "Crore": "Lakh", "Lakh": "Crore", "Lakhs": "Crore"}
    bare = _bare(old)
    return old.replace(bare, swap.get(bare, bare))


def _date(old: str, rng) -> str | None:
    if year := re.search(r"20\d\d", old):
        new = int(year[0]) + rng.choice([-2, -1, 1, 2, 3])
        text = old[: year.start()] + str(new) + old[year.end() :]
        if tail := re.fullmatch(r"(20\d\d)-(\d\d)(\W*)", text):  # 2022-23
            return f"{new}-{(new + 1) % 100:02d}{tail[3]}"
        return text
    return None


def _identity(old: str, rng) -> str:
    places = [at for at, c in enumerate(old) if c.isalnum()]
    at = rng.choice(places)
    pool = string.digits if old[at].isdigit() else string.ascii_uppercase
    return old[:at] + rng.choice(pool.replace(old[at], "")) + old[at + 1 :]


def _name(old: str, rng) -> str:
    bare = _bare(old)
    pool = facts.FIRST if bare in facts.FIRST else facts.TRADE
    return old.replace(bare, rng.choice([n for n in pool if n != bare]))


_NEW = {
    "C1": _amount,
    "C2": _small_amount,
    "C3": _unit,
    "C4": _date,
    "C5": _identity,
    "C6": _name,
}


# --- Whole words and lines ---


def _flip(word, layer, truth):
    """Turn a statement into its opposite, by removing "not" or swapping one word."""
    at = _find(word, layer)
    if at is None:
        return None
    old, bare = layer[at], _bare(word.text)
    if bare == "not":
        after = " ".join(w.text for w in truth if w.fact == word.fact and w != word)
        changed = layer[:at] + layer[at + 1 :]
        return changed, Change("C7", f"not {after}", old.text, "", old.box)
    if bare in _OPPOSITE:
        new = word.text.replace(bare, _OPPOSITE[bare])
        changed = [*layer]
        changed[at] = LayerWord(new, old.box)
        return changed, Change("C7", word.text, old.text, new, old.box)
    return None


def _add_line(layer, truth, rng):
    text = rng.choice(_ADDED).format(n=f"{rng.uniform(5, 95):.2f}")
    for _ in range(200):
        x, y = rng.uniform(0.08, 0.5), rng.uniform(0.1, 0.92)
        tall, one = 0.011, 0.0095  # the height of a line and the width of a letter
        whole = (x, y, x + one * len(text), y + tall)
        if any(_near(whole, w.box) for w in [*truth, *layer]):
            continue
        words = []
        for piece in text.split():
            words.append(LayerWord(piece, (x, y, x + one * len(piece), y + tall)))
            x += one * (len(piece) + 1)
        # Put the line where it belongs in reading order.
        at = sum(w.box[1] < y for w in layer)
        return [*layer[:at], *words, *layer[at:]], Change("C8", "", "", text, whole)
    return None


def _near(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] + 0.01 and b[1] < a[3] + 0.01


def _drop_line(layer, truth):
    line = [w for w in truth if w.warning]
    gone = {at for w in line if (at := _find(w, layer)) is not None}
    if len(gone) < 0.7 * len(line):
        return None
    before = " ".join(layer[at].text for at in sorted(gone))
    boxes = [w.box for w in line]
    whole = (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )
    # Also drop any scraps that Tesseract read inside the same line.
    changed = [
        w
        for at, w in enumerate(layer)
        if at not in gone
        and not (
            whole[0] < (w.box[0] + w.box[2]) / 2 < whole[2]
            and whole[1] < (w.box[1] + w.box[3]) / 2 < whole[3]
        )
    ]
    shown = " ".join(w.text for w in line)
    return changed, Change("C9", shown, before, "", whole)
