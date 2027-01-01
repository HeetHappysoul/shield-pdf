"""Tool 1: pulls out the stored text with its position. It never looks at the picture.

Positions are shares of the page from 0 to 1, measured from the top left, so they can
be compared with the OCR positions at any picture size.
"""

import ctypes
import math
from dataclasses import dataclass

import pypdfium2 as pdfium
import pypdfium2.raw as raw

type Box = tuple[float, float, float, float]  # left, top, right, bottom

INVISIBLE = 3  # the PDF way to say "this text is not drawn"
_GRID = 100_000  # fine enough to turn positions into shares without rounding errors
_PICTURE_OR_TEXT = [raw.FPDF_PAGEOBJ_IMAGE, raw.FPDF_PAGEOBJ_TEXT]
SCAN_SHARE = 0.5  # a page that is at least half covered by a picture is a scan


@dataclass(frozen=True)
class StoredWord:
    text: str
    box: Box
    mode: int = INVISIBLE  # how the PDF says to draw it
    size: float = 10.0  # height of the letters on the page, in points
    color: tuple[int, int, int, int] = (0, 0, 0, 255)
    slant: float = 0.0  # degrees, as it lies on the page

    @property
    def is_level(self) -> bool:
        """OCR reads level lines only. A diagonal watermark would confuse it."""
        return abs(self.slant) < 10


def page_kind(page: pdfium.PdfPage, words: list[StoredWord]) -> str:
    """scan-with-text, scan-without-text or normal."""
    width, height = page.get_size()
    covered = 0.0
    texts = on_top = 0  # visible text on top of the pictures wasn't read from them
    for item in page.get_objects(filter=_PICTURE_OR_TEXT, max_depth=4):
        if item.type == raw.FPDF_PAGEOBJ_TEXT:
            texts += 1
            on_top += raw.FPDFTextObj_GetTextRenderMode(item) != INVISIBLE
            continue
        left, bottom, right, top = item.get_bounds()
        wide = min(right, width) - max(left, 0)
        tall = min(top, height) - max(bottom, 0)
        covered += max(0.0, wide) * max(0.0, tall)
        on_top = 0
    letterhead = on_top > texts / 2
    if covered >= SCAN_SHARE * width * height and not letterhead:
        return "scan-with-text" if words else "scan-without-text"
    if not words and any(True for _ in page.get_objects(max_depth=1)):
        return "scan-without-text"  # drawn shapes only, so there is nothing to compare
    return "normal"


def stored_words(page: pdfium.PdfPage) -> list[StoredWord]:
    text = page.get_textpage()
    words: list[StoredWord] = []
    letters: list[tuple[str, Box]] = []
    look: tuple | None = None

    def finish():
        nonlocal letters, look
        if letters:
            boxes = [box for _, box in letters]
            box = (
                min(b[0] for b in boxes),
                min(b[1] for b in boxes),
                max(b[2] for b in boxes),
                max(b[3] for b in boxes),
            )
            words.append(StoredWord(_whole("".join(c for c, _ in letters)), box, *look))
        letters, look = [], None

    for at in range(text.count_chars()):
        code = raw.FPDFText_GetUnicode(text, at)
        character = chr(code) if 0 < code < 0x110000 else ""
        if not character or character.isspace() or code in (0xFFFE, 0xFFFF):
            finish()
            continue
        box = _box(page, text, at)
        if box is None:
            continue
        if letters and _far(letters[-1][1], box):
            finish()
        look = look or _look(page, text, at)
        letters.append((character, box))
    finish()
    return words


def _whole(text: str) -> str:
    """PDFium gives an emoji or a rare letter as two halves. Join them. A half without
    its partner is a broken character, and it becomes the usual sign for one."""
    if any(0xD800 <= ord(c) < 0xE000 for c in text):
        return text.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
    return text


def _far(last: Box, new: Box) -> bool:
    """Some PDFs have no spaces at all, only gaps."""
    tall = max(last[3] - last[1], new[3] - new[1], 1e-6)
    return new[0] - last[2] > tall or new[2] < last[0] - tall or new[1] > last[3]


def _box(page, text, at: int) -> Box | None:
    left, right, bottom, top = (ctypes.c_double() for _ in range(4))
    if not raw.FPDFText_GetCharBox(text, at, left, right, bottom, top):
        return None
    corners = [
        _place(page, x.value, y.value) for x in (left, right) for y in (bottom, top)
    ]
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    return min(xs), min(ys), max(xs), max(ys)


def _place(page, x: float, y: float) -> tuple[float, float]:
    """Where a point lands on the drawn page. This also handles turned pages."""
    across, down = ctypes.c_int(), ctypes.c_int()
    raw.FPDF_PageToDevice(page, 0, 0, _GRID, _GRID, 0, x, y, across, down)
    return across.value / _GRID, down.value / _GRID


def _look(page, text, at: int) -> tuple[int, float, tuple, float]:
    item = raw.FPDFText_GetTextObject(text, at)
    mode = raw.FPDFTextObj_GetTextRenderMode(item) if item else 0
    red, green, blue, alpha = (ctypes.c_uint(0) for _ in range(4))
    raw.FPDFText_GetFillColor(text, at, red, green, blue, alpha)
    matrix = raw.FS_MATRIX()
    scale, slant = 1.0, 0.0
    if raw.FPDFText_GetMatrix(text, at, matrix):
        scale = (matrix.c**2 + matrix.d**2) ** 0.5
        turned = math.degrees(math.atan2(matrix.b, matrix.a)) - page.get_rotation()
        slant = (turned + 180) % 360 - 180
    size = raw.FPDFText_GetFontSize(text, at) * scale
    return mode, size, (red.value, green.value, blue.value, alpha.value), slant
