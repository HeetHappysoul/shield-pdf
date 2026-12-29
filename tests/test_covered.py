"""Normal PDFs whose real text is covered by something else. Shield 0.1 said "No
mismatch found" for these. Every file is made up."""

import io

import pytest
from helpers import digital
from PIL import Image, ImageDraw

from shield_pdf.report import Result
from shield_pdf.scan import scan
from shield_pdf.testset.page import load_font

LINES = [
    "Certificate of annual turnover",
    "Client: Aarohi Textiles Private Limited",
    "The turnover for the year 2025-26 is given below.",
    "Turnover: Rs. 99.00 Cr",
    "The figures agree with the books of the client.",
]
LEFT, TOP, STEP = 60, 130, 24  # points. Each line stands on TOP + STEP * number
AMOUNT = LEFT + 76  # where "99.00 Cr" starts


def write(pdf):
    pdf.set_font("Helvetica", size=12)
    for at, line in enumerate(LINES):
        pdf.text(LEFT, TOP + STEP * at, line)


def picture(lines, wide, tall, size=12, step=STEP) -> io.BytesIO:
    """Printed words as a picture of `wide` x `tall` points, at 200 dots per inch."""
    scale = 200 / 72
    image = Image.new("RGB", (round(wide * scale), round(tall * scale)), "white")
    pen = ImageDraw.Draw(image)
    for at, line in enumerate(lines):
        font = load_font("sans", round(size * scale * 0.9))
        place = (4 * scale, (size + step * at) * scale)
        pen.text(place, line, "black", font, anchor="ls")
    out = io.BytesIO()
    image.save(out, "PNG")
    return out


def small_picture(pdf):
    write(pdf)
    pdf.image(picture(["4.90 Cr"], 70, 17), AMOUNT - 4, TOP + 3 * STEP - 12, 70, 17)


def part_scan(pdf):
    """A scan over the lower lines. It covers about a fifth of the page."""
    write(pdf)
    seen = [line.replace("99.00", "4.90") for line in LINES]
    pdf.image(picture(seen, 480, 200), LEFT - 4, TOP - 12, 480, 200)


def white_box(pdf):
    write(pdf)
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(AMOUNT - 3, TOP + 3 * STEP - 12, 70, 17, style="F")
    pdf.text(AMOUNT, TOP + 3 * STEP, "4.90 Cr")


@pytest.mark.parametrize("trick", [small_picture, part_scan, white_box])
def test_a_covered_amount_is_serious_with_proof(tmp_path, trick):
    report = scan(digital(tmp_path / "a.pdf", trick))
    assert report.result is Result.SERIOUS
    found = report.findings[0]
    assert "4.90" in found.on_page
    assert "99.00" in found.stored
