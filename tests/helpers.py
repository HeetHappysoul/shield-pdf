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


def by_hand(path: Path, content: str) -> Path:
    """A PDF from raw drawing orders. fpdf2 can't make a switched-off layer (/L1) or
    see-through text (/G0, /G5)."""
    look = "/G0 << /ca 0 >> /G5 << /ca 0.05 >>"
    parts = [
        "<< /Type /Catalog /Pages 2 0 R /OCProperties "
        "<< /OCGs [6 0 R] /D << /Order [6 0 R] /OFF [6 0 R] >> >> >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> /Properties << /L1 6 0 R >> "
        f"/ExtGState << {look} >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        "<< /Type /OCG /Name (Old version) >>",
    ]
    file, places = "%PDF-1.7\n", []
    for number, part in enumerate(parts, start=1):
        places.append(len(file))
        file += f"{number} 0 obj\n{part}\nendobj\n"
    table = "".join(f"{place:010d} 00000 n \n" for place in places)
    end = f"trailer << /Size 7 /Root 1 0 R >>\nstartxref\n{len(file)}\n%%EOF\n"
    whole = f"{file}xref\n0 7\n0000000000 65535 f \n{table}{end}"
    path.write_bytes(whole.encode("latin-1"))
    return path
