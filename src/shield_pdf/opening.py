"""Opens an uploaded PDF carefully. Every file is untrusted.

Nothing in the PDF is ever run: Shield only reads text and draws pages. Links are not
followed. Filled form fields are drawn, because a person sees them too. Their scripts
can't run: this build of PDFium has no script engine, and a test checks that.
"""

from contextlib import contextmanager
from pathlib import Path

import pypdfium2 as pdfium

MAX_BYTES = 30 * 1024 * 1024
MAX_PAGES = 20
MAX_SIDE_POINTS = 5000  # about 1.7 metres
MIN_SIDE_POINTS = 20  # 7 mm. Nobody can read a smaller page
MAX_PICTURE = 150_000_000  # pixels in one picture. A4 at 600 dpi has 35 million
MAX_SECONDS = 300


class CannotCheck(Exception):
    """The file could not be checked. The message is shown to the person."""


def _check_pages(document: pdfium.PdfDocument) -> None:
    pictures = [pdfium.raw.FPDF_PAGEOBJ_IMAGE]
    try:
        for page in document:
            if max(page.get_size()) > MAX_SIDE_POINTS:
                raise CannotCheck("A page is too large to draw.")
            if min(page.get_size()) < MIN_SIDE_POINTS:
                raise CannotCheck("A page is too small to read.")
            for item in page.get_objects(filter=pictures, max_depth=4):
                wide, tall = item.get_px_size()
                if wide * tall > MAX_PICTURE:
                    raise CannotCheck("A picture in the file is too large.")
    except pdfium.PdfiumError as error:
        raise CannotCheck("A page of the PDF is damaged.") from error


@contextmanager
def open_pdf(path: Path, most_pages: int = MAX_PAGES):
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise CannotCheck(f"The file is larger than {MAX_BYTES // 2**20} MB.")
    with path.open("rb") as file:
        if b"%PDF-" not in file.read(1024):
            raise CannotCheck("This isn't a PDF file.")
    try:
        document = pdfium.PdfDocument(path)
        document.init_forms()
    except pdfium.PdfiumError as error:
        raise CannotCheck("The PDF is damaged or needs a password.") from error
    try:
        if len(document) == 0:
            raise CannotCheck("The PDF has no pages.")
        if len(document) > most_pages:
            raise CannotCheck(
                f"The PDF has {len(document)} pages. The limit is {most_pages}."
            )
        _check_pages(document)
        yield document
    finally:
        document.close()
