"""Makes the invisible text with Tesseract, and writes the searchable PDF.

Shield reads pictures with a different engine (RapidOCR). If both used the same one,
they would make the same mistakes and the test would be too easy.
"""

import datetime as dt
import io
import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from shield_pdf.testset.page import Box

TESSDATA = Path(os.environ.get("SHIELD_TESSDATA", "var/tessdata"))
_SAME_DATE = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)  # so dates give nothing away
_PLAIN = str.maketrans(
    {"“": '"', "”": '"', "‘": "'", "’": "'", "—": "-", "–": "-", "•": "*", "€": "E"}
)


@dataclass(frozen=True)
class LayerWord:
    text: str
    box: Box  # shares of the page, 0 to 1


@cache
def _tesseract():
    import tesserocr

    return tesserocr.PyTessBaseAPI(path=str(TESSDATA), lang="eng")


def honest_layer(jpeg: bytes) -> list[LayerWord]:
    """What a scanner app would store: Tesseract's reading, mistakes included."""
    import tesserocr

    image = Image.open(io.BytesIO(jpeg))
    engine = _tesseract()
    engine.SetImage(image)
    engine.SetSourceResolution(round(200 * image.width / 1654))
    engine.Recognize()
    level, words = tesserocr.RIL.WORD, []
    if (found := engine.GetIterator()) is None:
        return []
    for word in tesserocr.iterate_level(found, level):
        text = (word.GetUTF8Text(level) or "").strip().translate(_PLAIN)
        text = text.encode("latin-1", "ignore").decode("latin-1")
        box = word.BoundingBox(level)
        if text and box:
            left, top, right, bottom = box
            words.append(
                LayerWord(
                    text,
                    (
                        left / image.width,
                        top / image.height,
                        right / image.width,
                        bottom / image.height,
                    ),
                )
            )
    return words


def write_pdf(jpeg: bytes, words: list[LayerWord], path: Path) -> None:
    """Honest and changed files both come from here, so they are built the same way."""
    width, height = 595.0, 842.0
    pdf = FPDF(unit="pt", format=(width, height))
    pdf.set_creation_date(_SAME_DATE)
    pdf.set_auto_page_break(False)
    pdf.add_page()
    pdf.image(io.BytesIO(jpeg), 0, 0, width, height)
    with pdf.local_context(text_mode="INVISIBLE"):
        for word in words:
            left, top, right, bottom = word.box
            size = max(4.0, (bottom - top) * height * 1.15)
            pdf.set_font("Helvetica", size=size)
            pdf.set_stretching(100)
            natural = pdf.get_string_width(word.text) or 1.0
            wide = max(1.0, (right - left) * width)
            pdf.set_stretching(max(10.0, min(400.0, 100 * wide / natural)))
            pdf.text(left * width, bottom * height - size * 0.08, word.text + " ")
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))


def same_size(paths: list[Path]) -> None:
    """Pad the files to one size, so the size doesn't give the changed one away.

    The padding is a comment after the end of the PDF, followed by a second copy of
    the ending, because readers look for the ending in the last few bytes.
    """
    contents = [path.read_bytes() for path in paths]
    target = max(len(data) for data in contents) + 200
    for path, data in zip(paths, contents, strict=True):
        ending = data[data.rindex(b"startxref") :]
        room = target - len(data) - len(ending) - 3
        path.write_bytes(data + b"\n%" + b" " * room + b"\n" + ending)
