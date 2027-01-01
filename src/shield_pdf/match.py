"""Lines up the stored words with the printed words, by position, and finds every
place where the two don't say the same thing.

Words that cover the same place on the page belong together. OCR may split one word
into two or join two into one, so a place can hold several words from each side.
"""

import re
import unicodedata
from dataclasses import dataclass, replace

import numpy as np
from rapidfuzz import fuzz

from shield_pdf.kinds import is_not
from shield_pdf.picture import SeenWord
from shield_pdf.textlayer import Box, StoredWord

_SHARE = 0.4  # how much of the smaller word must overlap


@dataclass(frozen=True)
class Difference:
    """One place on the page where the two layers disagree."""

    kind: str  # changed, added (only stored) or missing (only printed)
    stored: str  # what an AI would read
    seen: str  # what the picture shows
    box: Box
    sure: float  # how sure the first reading is, 0 to 1
    second: str  # what the second reading of the picture says at this place
    before: str = ""  # the printed words just before it on the same line
    after: str = ""


@dataclass(frozen=True)
class Comparison:
    differences: list[Difference]
    places: int  # how many places were compared
    same: int  # how many of them said the same
    only_seen: int = 0  # on a normal page: printed words that nobody stored

    @property
    def share(self) -> float:
        return self.same / max(self.places, 1)


def compare(
    stored: list[StoredWord],
    first: list[SeenWord],
    second: list[SeenWord],
    typed: bool = False,
) -> Comparison:
    """`typed` is for normal pages, where the stored text is exact and not a reading."""
    if typed:
        first, second = _unglue(first, stored), _unglue(second, stored)
    stored = _drop_shown_twins(stored, first)
    groups = _group(stored, first)
    groups = _join_neighbours(groups)
    differences, same = [], 0
    for mine, theirs in groups:
        mine, theirs = _trim(mine, theirs)
        stored_text, seen_text = _joined(mine), _joined(theirs)
        if _agree((mine, theirs)):
            same += 1
            continue
        box = _around([w.box for w in (theirs or mine)])
        kind = "changed" if mine and theirs else "added" if mine else "missing"
        differences.append(
            Difference(
                kind=kind,
                stored=stored_text,
                seen=seen_text,
                box=box,
                sure=min((w.sure for w in theirs), default=0.0),
                second=_at(second, box),
                before=_beside(first, box, -1),
                after=_beside(first, box, +1),
            )
        )
    joined, differences = _join_lines(differences), []
    for d in joined:
        if _slipped(d, stored, first):
            same += len((d.stored or d.seen).split())
        else:
            differences.append(d)
    places = len(groups)
    only_seen = 0
    if typed:  # a logo or a chart has words that nobody stored, so they don't count
        kept = [d for d in differences if d.kind != "missing" or is_not(d.seen)]
        only_seen = sum(len(d.seen.split()) for d in differences if d not in kept)
        places -= sum(not mine for mine, _ in groups)
        differences = kept
    return Comparison(differences, places, min(same, places), only_seen)


# --- When do two texts say the same? ---

_LOOKALIKE = str.maketrans(
    {"“": '"', "”": '"', "‘": "'", "’": "'", "—": "-", "–": "-", "−": "-", "|": ""}
)


def plain(text: str) -> str:
    """What counts when two texts are compared. Two ways to write a value are equal."""
    return _NUMBER.sub(_same_way, letters(text))


def letters(text: str) -> str:
    """The text without spaces, capitals and loose punctuation. Dots, commas, slashes
    and dashes stay only between two digits, where they can change a value."""
    text = unicodedata.normalize("NFKC", text).translate(_LOOKALIKE).casefold()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[^\w.,/%₹-]|_", "", text)
    return re.sub(r"(?<!\d)[.,/-]+|[.,/-]+(?!\d)", "", text)


# A number on its own. A part of a date or of a longer ID doesn't count.
_NUMBER = re.compile(
    r"(?:(?<![\w.,/-])|(?<=rs)|(?<=inr))\d[\d,]*(?:\.\d+)?(?!\d|[.,/-]\d)"
)
_GROUPED = re.compile(r"\d{1,3}(?:,\d{2,3})*,\d{3}")


def _same_way(found: re.Match) -> str:
    """8,25,583.00 and 825,583 become 825583, because they are the same value."""
    whole, _, rest = found[0].partition(".")
    if _GROUPED.fullmatch(whole):
        whole = whole.replace(",", "")
    rest = rest.rstrip("0")
    return f"{whole}.{rest}" if rest else whole


# --- Putting words together ---


def _group(stored, seen) -> list[tuple[list, list]]:
    """Connect every pair of words that overlap, then collect the connected words."""
    count = len(stored)
    parent = list(range(count + len(seen)))

    def top(at):
        while parent[at] != at:
            parent[at] = parent[parent[at]]
            at = parent[at]
        return at

    if stored and seen:
        a = np.array([w.box for w in stored])[:, None, :]
        b = np.array([w.box for w in seen])[None, :, :]
        wide = np.minimum(a[..., 2], b[..., 2]) - np.maximum(a[..., 0], b[..., 0])
        tall = np.minimum(a[..., 3], b[..., 3]) - np.maximum(a[..., 1], b[..., 1])
        least_wide = np.minimum(a[..., 2] - a[..., 0], b[..., 2] - b[..., 0])
        least_tall = np.minimum(a[..., 3] - a[..., 1], b[..., 3] - b[..., 1])
        linked = (wide > _SHARE * least_wide) & (tall > _SHARE * least_tall)
        for i, j in zip(*np.nonzero(linked), strict=True):
            parent[top(i)] = top(count + j)
    groups: dict[int, tuple[list, list]] = {}
    for at, word in enumerate([*stored, *seen]):
        groups.setdefault(top(at), ([], []))[at >= count].append(word)
    return [
        (sorted(a, key=_left), sorted(b, key=_left))
        for a, b in sorted(groups.values(), key=_reading_order)
    ]


def _drop_shown_twins(stored: list[StoredWord], seen: list[SeenWord]):
    """Someone can cover a word with a box and write another one on top. Both are stored
    at the same place. The one that the page shows is explained, so it is left out, and
    the other one is compared with the page. The same word stored twice counts once."""
    if len(stored) < 2:
        return stored
    boxes = np.array([w.box for w in stored])
    wide, tall = boxes[:, 2] - boxes[:, 0], boxes[:, 3] - boxes[:, 1]
    gone: set[int] = set()
    for at in range(len(stored)):
        box = boxes[at]
        share_x = np.minimum(boxes[:, 2], box[2]) - np.maximum(boxes[:, 0], box[0])
        share_y = np.minimum(boxes[:, 3], box[3]) - np.maximum(boxes[:, 1], box[1])
        same = (share_x > _SHARE * np.minimum(wide, wide[at])) & (
            share_y > 0.5 * np.maximum(tall, tall[at])
        )
        twins = [i for i in np.flatnonzero(same) if i != at and i not in gone]
        if twins and (text := plain(stored[at].text)):
            shown = [plain(w.text) for w in seen if _overlap(w.box, box)]
            if text in shown or text in (plain(stored[i].text) for i in twins):
                gone.add(at)
    return [w for at, w in enumerate(stored) if at not in gone]


def _overlap(a: Box, b: Box) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _unglue(seen: list[SeenWord], stored: list[StoredWord]) -> list[SeenWord]:
    """OCR can glue a value to its neighbours, such as "Rs.85.55Lakh". Cut them off, so
    that the value is compared on its own."""
    result = []
    for word in seen:
        under = sorted((w for w in stored if _overlap(w.box, word.box)), key=_left)
        while len(under) > 1 and _starts(word.text, under[0].text):
            cut, size = under[1].box[0], len(under.pop(0).text)
            start, word = _cut(word, size, cut)
            result.append(start)
        ends = []
        while len(under) > 1 and _starts(word.text[::-1], under[-1].text[::-1]):
            cut, size = under[-2].box[2], len(under.pop().text)
            word, end = _cut(word, len(word.text) - size, cut)
            ends.append(end)
        result += [word, *ends]
    return result


def _starts(text: str, part: str) -> bool:
    rest = text[len(part) :]
    return text.startswith(part) and (len(rest) > 2 or any(c.isdigit() for c in rest))


def _cut(word: SeenWord, letters: int, x: float) -> tuple[SeenWord, SeenWord]:
    left, top, right, bottom = word.box
    return (
        replace(word, text=word.text[:letters], box=(left, top, x, bottom)),
        replace(word, text=word.text[letters:], box=(x, top, right, bottom)),
    )


def _left(word) -> float:
    return word.box[0]


def _reading_order(group) -> tuple[float, float]:
    box = _around([w.box for side in group for w in side])
    return round((box[1] + box[3]) / 2, 2), box[0]


def _join_neighbours(groups):
    """A short word can land in the group next to it. If joining two neighbours makes
    both sides say the same, the difference was only in the splitting."""
    left = {at: g for at, g in enumerate(groups)}
    wrong = [at for at, g in left.items() if not _agree(g)]
    boxes = [_around([w.box for side in g for w in side]) for g in groups]
    for at in wrong:
        if at not in left or _agree(left[at]):
            continue
        for other in [*left]:
            if other == at or not _next_to(boxes[at], boxes[other]):
                continue
            both = tuple(
                sorted(a + b, key=_left)
                for a, b in zip(left[at], left[other], strict=True)
            )
            if _agree(both):
                left[at] = both
                boxes[at] = _around([boxes[at], boxes[other]])
                del left[other]
                break
    return [left[at] for at in sorted(left)]


def _agree(group) -> bool:
    a, b = ([plain(w.text) for w in side] for side in group)
    return "".join(a) == "".join(b) or sorted(a) == sorted(b)


def _next_to(a: Box, b: Box) -> bool:
    tall = min(a[3] - a[1], b[3] - b[1])
    if min(a[3], b[3]) - max(a[1], b[1]) < 0.5 * tall:
        return False
    return max(a[0], b[0]) - min(a[2], b[2]) < 1.5 * tall


def _trim(mine: list, theirs: list) -> tuple[list, list]:
    """Drop the equal words at both ends, so that only the difference is left."""
    if len(mine) < 2 or len(theirs) < 2:
        return mine, theirs
    mine, theirs = [*mine], [*theirs]
    for end in (0, -1):
        while mine and theirs and plain(mine[end].text) == plain(theirs[end].text):
            if len(mine) == 1 and len(theirs) == 1:
                return mine, theirs
            mine.pop(end)
            theirs.pop(end)
    return mine, theirs


def _join_lines(differences: list[Difference]) -> list[Difference]:
    """Added or missing words that stand side by side are one line, not many."""
    result: list[Difference] = []
    for new in differences:
        at = _line_to_extend(result, new)
        if at is not None:
            last = result[at]
            result[at] = Difference(
                kind=new.kind,
                stored=f"{last.stored} {new.stored}".strip(),
                seen=f"{last.seen} {new.seen}".strip(),
                box=_around([last.box, new.box]),
                sure=min(last.sure, new.sure),
                second=f"{last.second} {new.second}".strip(),
                before=last.before,
                after=new.after,
            )
        else:
            result.append(new)
    return result


def _line_to_extend(result: list[Difference], new: Difference) -> int | None:
    if new.kind == "changed":
        return None
    for at in range(len(result) - 1, max(-1, len(result) - 30), -1):
        last = result[at]
        if (
            last.kind == new.kind
            and new.box[0] > last.box[0]
            and _next_to(last.box, new.box)
        ):
            return at
    return None


def _slipped(d: Difference, stored: list[StoredWord], seen: list[SeenWord]) -> bool:
    """In some files the text layer sits a little too high, too low or at an angle. If
    all the words are on the other side within about two lines, nothing really differs.

    A changed value never counts as slipped, even if the stored value is printed close
    by, because swapping two values is a real change."""
    left, top, right, bottom = d.box
    tall = bottom - top

    def near(words) -> list[str]:
        return [
            plain(w.text)
            for w in words
            if w.box[3] > top - 2 * tall
            and w.box[1] < bottom + 2 * tall
            and w.box[2] > left - 3 * tall
            and w.box[0] < right + 3 * tall
        ]

    if d.kind == "changed":
        extra = _parts(d.stored)
        for word in _parts(d.seen):
            if word not in extra:
                return False
            extra.remove(word)
        if any(c.isdigit() for word in extra for c in word):
            return False
        return bool(extra) and _all_in(extra, near(seen))
    text, others = (d.stored, seen) if d.kind == "added" else (d.seen, stored)
    if len(plain(text)) < 4:
        return False
    return _all_in(_parts(text), near(others))


def _parts(text: str) -> list[str]:
    return [p for word in text.split() if (p := plain(word))]


def _all_in(words: list[str], printed: list[str]) -> bool:
    """Numbers must be equal. Ordinary words may have a scanning mistake."""
    whole = "".join(printed)
    for word in words:
        if any(c.isdigit() for c in word):
            if word not in printed:
                return False
        elif is_not(word):  # "not" is also a part of "notice"
            if word not in printed:
                return False
        elif len(word) < 4:
            if word not in printed and word not in whole:
                return False
        elif not any(fuzz.partial_ratio(word, p) >= 80 for p in printed if len(p) > 2):
            return False
    return bool(words)


def is_sideways(box: Box, text: str) -> bool:
    """Text that runs up or down the edge of a page. OCR doesn't read it."""
    return len(text) >= 4 and (box[3] - box[1]) * 1.41 > 1.5 * (box[2] - box[0])


# --- Small helpers ---


def _joined(words) -> str:
    return " ".join(w.text for w in words)


def _around(boxes) -> Box:
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def _at(words: list[SeenWord], box: Box) -> str:
    """What a reading says inside a box."""
    inside = []
    for word in words:
        a = word.box
        wide = min(a[2], box[2]) - max(a[0], box[0])
        tall = min(a[3], box[3]) - max(a[1], box[1])
        if wide > 0.5 * (a[2] - a[0]) and tall > 0.4 * min(
            a[3] - a[1], box[3] - box[1]
        ):
            inside.append(word)
    return _joined(sorted(inside, key=_left))


def _beside(words: list[SeenWord], box: Box, side: int) -> str:
    """Up to four printed words just before (-1) or after (+1) a place."""
    middle, tall = (box[1] + box[3]) / 2, box[3] - box[1]
    row = [w for w in words if abs((w.box[1] + w.box[3]) / 2 - middle) < 0.6 * tall]
    row.sort(key=_left)
    if side < 0:
        return _joined([w for w in row if (w.box[0] + w.box[2]) / 2 < box[0]][-4:])
    return _joined([w for w in row if (w.box[0] + w.box[2]) / 2 > box[2]][:4])
