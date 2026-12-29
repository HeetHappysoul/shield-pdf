"""Everything the web page needs to show one file: the report, a picture of each page
and the stored words. It is made in the worker process, so the app itself never opens
an untrusted PDF."""

import base64
import io
from pathlib import Path

from PIL import Image
from pydantic import BaseModel

from shield_pdf import picture, textlayer
from shield_pdf.opening import CannotCheck, open_pdf
from shield_pdf.report import Report
from shield_pdf.scan import scan
from shield_pdf.textlayer import Box

_LONGEST = 1500


class PageView(BaseModel):
    number: int
    width: int
    height: int
    jpeg: str  # base64
    words: list[tuple[str, Box]]


class Bundle(BaseModel):
    report: Report
    pages: list[PageView]


def bundle(path: Path) -> Bundle:
    report = scan(path)
    views = []
    try:
        with open_pdf(path) as document:
            for number, page in enumerate(document, start=1):
                drawn = picture.draw(page, _LONGEST)
                out = io.BytesIO()
                Image.fromarray(drawn[:, :, ::-1]).save(out, "JPEG", quality=72)
                views.append(
                    PageView(
                        number=number,
                        width=drawn.shape[1],
                        height=drawn.shape[0],
                        jpeg=base64.b64encode(out.getvalue()).decode(),
                        words=[(w.text, w.box) for w in textlayer.stored_words(page)],
                    )
                )
    except CannotCheck:
        views = []
    return Bundle(report=report, pages=views)
