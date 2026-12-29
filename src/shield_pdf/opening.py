"""Opens an uploaded PDF carefully. Every file is untrusted.

Nothing in the PDF is ever run: Shield only reads text and draws pages. Links are not
followed and scripts are ignored, because PDFium is used without its form engine.
"""

from contextlib import contextmanager
from pathlib import Path

import pypdfium2 as pdfium

MAX_BYTES = 30 * 1024 * 1024
MAX_PAGES = 20
MAX_SIDE_POINTS = 5000  # about 1.7 metres
MAX_SECONDS = 300


class CannotCheck(Exception):
    """The file could not be checked. The message is shown to the person."""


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
    except pdfium.PdfiumError as error:
        raise CannotCheck("The PDF is damaged or needs a password.") from error
    try:
        if len(document) == 0:
            raise CannotCheck("The PDF has no pages.")
        if len(document) > most_pages:
            raise CannotCheck(
                f"The PDF has {len(document)} pages. The limit is {most_pages}."
            )
        for page in document:
            if max(page.get_size()) > MAX_SIDE_POINTS:
                raise CannotCheck("A page is too large to draw.")
        yield document
    finally:
        document.close()
