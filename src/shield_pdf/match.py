"""Lines up the stored words with the printed words, by position, and finds every
place where the two don't say the same thing.

Words that cover the same place on the page belong together. OCR may split one word
into two or join two into one, so a place can hold several words from each side.
"""

import re
import unicodedata
from dataclasses import dataclass

import numpy as np
from rapidfuzz import fuzz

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


def compare(
    stored: list[StoredWord], first: list[SeenWord], second: list[SeenWord]
) -> Comparison:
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
    same = min(same, len(groups))
    return Comparison(differences, len(groups), same)


# --- When do two texts say the same? ---

_LOOKALIKE = str.maketrans(
    {"“": '"', "”": '"', "‘": "'", "’": "'", "—": "-", "–": "-", "−": "-", "|": ""}
)


def plain(text: str) -> str:
    """The text without spaces, capitals and loose punctuation. Dots, commas, slashes
    and dashes stay only between two digits, where they can change a value."""
    text = unicodedata.normalize("NFKC", text).translate(_LOOKALIKE).casefold()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[^\w.,/%₹-]|_", "", text)
    text = re.sub(r"(?<!\d)[.,/-]+|[.,/-]+(?!\d)", "", text)
    return text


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
    """In some files the whole text layer sits a little too high or too low. If the
    same words are on the other side within about two lines, nothing really differs."""
    if d.kind == "changed":
        return False
    text, others = (d.stored, seen) if d.kind == "added" else (d.seen, stored)
    left, top, right, bottom = d.box
    tall = bottom - top
    near = [
        w
        for w in others
        if w.box[3] > top - 2 * tall
        and w.box[1] < bottom + 2 * tall
        and w.box[2] > left - 3 * tall
        and w.box[0] < right + 3 * tall
    ]
    rows: dict[int, list] = {}
    for word in near:
        middle = (word.box[1] + word.box[3]) / 2
        rows.setdefault(round((middle - top) / max(tall, 1e-6)), []).append(word)
    lines = [_joined(sorted(row, key=_left)) for row in rows.values()]
    wanted = plain(text)
    return len(wanted) >= 4 and any(
        fuzz.partial_ratio(wanted, plain(line)) >= 85
        and len(plain(line)) >= len(wanted)
        for line in lines
    )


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
