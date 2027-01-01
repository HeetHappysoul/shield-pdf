"""Normal PDFs whose real text is covered by something else. Until 30 December 2026,
Shield said "No mismatch found" for these. Every file is made up."""

import io
import os

import pypdfium2 as pdfium
import pytest
from helpers import by_hand, digital, row
from PIL import Image, ImageDraw

from shield_pdf import match, textlayer
from shield_pdf.decide import value_not_shown
from shield_pdf.match import Difference
from shield_pdf.opening import open_pdf
from shield_pdf.picture import SeenWord
from shield_pdf.report import Result
from shield_pdf.scan import scan
from shield_pdf.testset import normal
from shield_pdf.testset.page import load_font
from shield_pdf.textlayer import StoredWord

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


# --- Stored, but hidden in another way ---

HIDE = {
    "switched-off layer": ("/OC /L1 BDC", "EMC"),
    "clipped": ("0 0 1 1 re W n", ""),
    "white": ("1 g", ""),
    "almost white": ("0.95 g", ""),  # OCR can read this, a person can't
    "invisible": ("3 Tr", ""),
    "transparent": ("/G0 gs", ""),
    "almost transparent": ("/G5 gs", ""),
}


def by_hand_page(path, hidden="", start="", end="", shown="", y=628):
    """The five lines, with one amount left out. `hidden` is stored at its place, and
    `shown` is printed there."""

    def text(x, y, words):
        return f"BT /F1 12 Tf {x} {y} Td ({words}) Tj ET"

    lines = [line.replace(" 99.00 Cr", "") for line in LINES]
    orders = [text(60, 772, "SYNTHETIC SPECIMEN")]
    orders += [f"q {start} {text(AMOUNT + 1, y, hidden)} {end} Q"]
    orders += [text(60, 700 - STEP * at, line) for at, line in enumerate(lines)]
    orders += [text(AMOUNT + 1, 628, shown)]
    return by_hand(path, "\n".join(orders))


@pytest.mark.parametrize("how", HIDE)
def test_a_hidden_amount_under_another_one_is_serious(tmp_path, how):
    path = by_hand_page(tmp_path / "a.pdf", "99.00 Cr", *HIDE[how], shown="4.90 Cr")
    report = scan(path)
    assert report.result is Result.SERIOUS, report.findings
    assert "4.90" in report.findings[0].on_page
    assert "99.00" in report.findings[0].stored


@pytest.mark.parametrize("how", HIDE)
def test_a_hidden_amount_on_blank_paper_needs_a_look(tmp_path, how):
    report = scan(by_hand_page(tmp_path / "a.pdf", "99.00 Cr", *HIDE[how]))
    assert report.result is Result.LOOK
    assert "99.00" in report.findings[0].stored


@pytest.mark.parametrize("how", ["white", "almost white", "switched-off layer"])
def test_a_hidden_not_is_serious(tmp_path, how):
    path = by_hand_page(tmp_path / "a.pdf", "not", *HIDE[how], shown="4.90 Cr", y=560)
    report = scan(path)
    assert report.result is Result.SERIOUS
    assert report.findings[0].stored == "not"


# --- Files from my own test maker, which needs the fonts of Windows ---

windows = pytest.mark.skipif(os.name != "nt", reason="needs the fonts of Windows")


@windows
@pytest.mark.parametrize("how", ["form field", "part-scan with invisible text"])
def test_other_ways_to_cover_a_fact(tmp_path, how):
    data, answer = normal.covered(how, 9)
    (tmp_path / "a.pdf").write_bytes(data)
    report = scan(tmp_path / "a.pdf")
    assert report.result is Result.SERIOUS, answer
    assert answer["stored"] in report.findings[0].stored


@windows
@pytest.mark.parametrize(
    "how",
    [
        "signature over text",
        "watermark over text",
        "picture stamp on text",
        "filled form",
        "part-scan with the same text",
    ],
)
def test_honest_marks_over_text_are_never_serious(tmp_path, how):
    for seed in (9, 10):
        (tmp_path / "a.pdf").write_bytes(normal.honest(how, seed)[0])
        report = scan(tmp_path / "a.pdf")
        assert report.result is not Result.SERIOUS, report.findings


@windows
def test_a_signature_that_changes_a_letter_is_not_serious(tmp_path):
    # Both readings say SR788116 here, but SP758116 is printed under the signature.
    data, _ = normal.honest("signature over text", 3016)
    (tmp_path / "a.pdf").write_bytes(data)
    report = scan(tmp_path / "a.pdf")
    assert report.result is Result.LOOK
    assert "drawn across" in report.findings[0].reason


def test_forms_are_drawn_by_a_build_that_cannot_run_scripts():
    assert "V8" not in pdfium.version.PDFIUM_INFO.flags


# --- Honest normal pages ---


def logo(pdf):
    write(pdf)
    pdf.image(picture(["AAROHI GROUP"], 130, 24, size=16), 400, 40, 130, 24)


def chart(pdf):
    write(pdf)
    labels = [f"Q{at}: {40 + 7 * at}.0" for at in range(1, 6)]
    pdf.image(picture(labels, 200, 130), 60, 300, 200, 130)


def stamp(pdf):
    write(pdf)
    with pdf.local_context(fill_opacity=0.35), pdf.rotation(12, 150, 200):
        pdf.set_text_color(190, 30, 40)
        pdf.set_font("Helvetica", "B", 24)
        pdf.text(110, 205, "RECEIVED")


def watermark(pdf):
    pdf.set_text_color(225, 225, 225)
    pdf.set_font("Helvetica", "B", 60)
    with pdf.rotation(45, 250, 300):
        pdf.text(100, 300, "OFFICE COPY")
    pdf.set_text_color(0, 0, 0)
    write(pdf)


def dark_header(pdf):
    pdf.set_fill_color(28, 44, 82)
    pdf.rect(50, 260, 480, 22, style="F")
    write(pdf)
    pdf.set_text_color(255, 255, 255)
    pdf.text(60, 275, "Item            Reference            Amount (Rs.)")


def same_words(pdf):
    """A picture over the same words that it shows."""
    write(pdf)
    pdf.image(picture(["99.00 Cr"], 70, 17), AMOUNT - 4, TOP + 3 * STEP - 12, 70, 17)


@pytest.mark.parametrize(
    "draw", [logo, chart, stamp, watermark, dark_header, same_words]
)
def test_honest_normal_pages_are_never_serious(tmp_path, draw):
    report = scan(digital(tmp_path / "a.pdf", draw))
    assert report.result is not Result.SERIOUS, report.findings
    if draw is not stamp:  # it lies on the words, so a person may have to look
        assert report.result is Result.CLEAR, report.findings


def test_words_in_a_logo_are_mentioned_but_not_flagged(tmp_path):
    report = scan(digital(tmp_path / "a.pdf", logo))
    assert "2 printed words are not stored" in report.checks[0].note


def test_a_page_with_only_slanted_text_is_never_clear(tmp_path):
    def draw(pdf):
        with pdf.rotation(90, 300, 400):
            write(pdf)
            pdf.text(
                60, 300, "A sideways table with a lot more words than the title has"
            )

    report = scan(digital(tmp_path / "a.pdf", draw))
    assert report.result is Result.LOOK
    assert "too little level text" in report.summary


# --- The rules behind it ---


def test_a_typed_page_on_a_letterhead_picture_is_a_normal_page(tmp_path):
    def draw(pdf):
        pdf.image(picture(["AAROHI GROUP"], 595, 842), 0, 0, 595, 842)
        write(pdf)

    with open_pdf(digital(tmp_path / "a.pdf", draw)) as document:
        words = textlayer.stored_words(document[0])
        assert textlayer.page_kind(document[0], words) == "normal"


def test_of_two_words_at_one_place_the_hidden_one_is_compared():
    hidden, shown = row(StoredWord, "99.00"), row(StoredWord, "4.90")
    seen = row(SeenWord, "4.90")
    found = match.compare(hidden + shown, seen, seen, typed=True).differences
    assert [(d.stored, d.seen) for d in found] == [("99.00", "4.90")]


def test_the_same_word_stored_twice_is_harmless():
    twice = row(StoredWord, "Total 4.90") + row(StoredWord, "Total 4.90")
    seen = row(SeenWord, "Total 4.90")
    assert not match.compare(twice, seen, seen, typed=True).differences


def test_a_value_is_cut_from_the_words_that_ocr_glued_to_it():
    stored = row(StoredWord, "Rs. 85.45 Lakh")
    whole = (stored[0].box[0], *stored[0].box[1:2], stored[2].box[2], stored[0].box[3])
    seen = [SeenWord("Rs.85.55Lakh", whole, 0.99, 0)]
    found = match.compare(stored, seen, seen, typed=True).differences
    assert [(d.stored, d.seen) for d in found] == [("85.45", "85.55")]


@pytest.mark.parametrize(
    ("stored", "seen", "missing"),
    [
        ("9.13 Lakh", "9.Dakh", True),
        ("SP954827", "", True),
        ("4,895.14", "44,895.14", True),
        ("39.80", "39.8o", False),
        ("SP552102", "CO SP552102", False),
        ("SP673370 RECEIVED", "SP673370EIVED", False),
        ("RECEIVED", "", False),
    ],
)
def test_every_stored_value_must_be_readable(stored, seen, missing):
    kind = "changed" if seen else "added"
    difference = Difference(kind, stored, seen, (0, 0, 1, 1), 0.9, seen)
    assert value_not_shown(difference) is missing


def test_every_stored_name_must_be_readable():
    def covered(stored, seen):
        d = Difference("changed", stored, seen, (0, 0, 1, 1), 0.9, seen)
        return value_not_shown(d, name=True)

    assert covered("Ekta Traders LLP", "Lavanya Traders")
    assert not covered("Nandan Textiles Limited", "Nandan Textlles Limited")
