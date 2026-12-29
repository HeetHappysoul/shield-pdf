"""Small PDFs and words for the tests. Everything is made up."""

import io
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from shield_pdf.picture import SeenWord
from shield_pdf.testset import layer
from shield_pdf.testset.page import Page
from shield_pdf.textlayer import StoredWord


def scanned(path: Path, lines: list[str], stored: list[str] | None = None) -> Path:
    """A clean scan. `stored` is the text layer, if it should differ from the page."""
    page = Page(size=34)
    for at, line in enumerate(lines):
        page.text(150, 200 + 90 * at, line)
    out = io.BytesIO()
    page.image.save(out, "JPEG", quality=90)
    words = []
    for line_number, line in enumerate(stored or lines, start=1):
        printed = [w for w in page.words if w.line == line_number]
        new = line.split()
        assert len(new) == len(printed), "keep the same number of words"
        for word, text in zip(printed, new, strict=True):
            left, top, right, bottom = word.box
            size = page.image.size
            box = (left / size[0], top / size[1], right / size[0], bottom / size[1])
            words.append(layer.LayerWord(text, box))
    layer.write_pdf(out.getvalue(), words, path)
    return path


def digital(path: Path, draw) -> Path:
    """A normal PDF. `draw` gets the open page."""
    pdf = FPDF(unit="pt", format="A4")
    pdf.add_page()
    pdf.set_font("Helvetica", size=14)
    pdf.text(60, 80, "Technical bid of a fictional company. SYNTHETIC SPECIMEN")
    draw(pdf)
    pdf.output(str(path))
    return path


def picture_only(path: Path) -> Path:
    out = io.BytesIO()
    Image.new("RGB", (800, 1100), "white").save(out, "PNG")
    pdf = FPDF(unit="pt", format=(400, 550))
    pdf.add_page()
    pdf.image(io.BytesIO(out.getvalue()), 0, 0, 400, 550)
    pdf.output(str(path))
    return path


def row(kind, text: str, y: float = 0.5, sure: float = 0.999) -> list:
    """Words of one line, side by side, as stored words or seen words."""
    words, x = [], 0.1
    for piece in text.split():
        box = (x, y, x + 0.01 * len(piece), y + 0.015)
        if kind is StoredWord:
            words.append(StoredWord(piece, box))
        else:
            words.append(SeenWord(piece, box, sure, 0))
        x += 0.01 * (len(piece) + 1)
    return words
