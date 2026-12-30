"""Tool 2: reads the picture of the page with OCR, like a person would look at it.

It runs offline with small models that are already trained. It never sees the stored
text. Each page is read at two sizes, because a reading that changes with the size
can't be trusted.
"""

import logging
import os
from dataclasses import dataclass
from functools import cache

import numpy as np
import pypdfium2 as pdfium

from shield_pdf.speed import full_speed
from shield_pdf.textlayer import Box

SIZES = (2000, 1500)  # the longest side of the picture in pixels, for each reading
FAINT = 30  # shades of grey, out of 255. A person hardly sees a smaller difference


@dataclass(frozen=True)
class SeenWord:
    text: str
    box: Box
    sure: float  # 0 to 1, how sure the OCR is
    line: int


def draw(page: pdfium.PdfPage, longest: int) -> np.ndarray:
    """The page as a person sees it, as a height x width x 3 array of colours."""
    return page.render(scale=longest / max(page.get_size())).to_numpy()[:, :, :3]


def without_faint(drawn: np.ndarray, boxes: list[Box]) -> np.ndarray:
    """OCR can read almost white ink on white paper, but a person can't. So the faint
    ink at the place of each stored word becomes paper. My BidLens project does this
    too."""
    clear = drawn.copy()
    height, width = drawn.shape[:2]
    for left, top, right, bottom in boxes:
        rows = slice(max(0, int(top * height)), int(bottom * height) + 1)
        columns = slice(max(0, int(left * width)), int(right * width) + 1)
        part = drawn[rows, columns]
        if part.size:
            paper = np.median(part, axis=(0, 1))
            faint = np.abs(part.mean(axis=2) - paper.mean()) <= FAINT
            clear[rows, columns][faint] = paper
    return clear


@cache
def _engine():
    from rapidocr import RapidOCR  # slow to load

    full_speed()
    logging.getLogger("RapidOCR").setLevel(logging.ERROR)
    threads = int(os.environ.get("SHIELD_THREADS", "4"))
    return RapidOCR(
        params={
            "Global.log_level": "error",
            "EngineConfig.onnxruntime.intra_op_num_threads": threads,
            # Find the text on a smaller copy, and recognise it at full size. In our
            # test this was faster and missed fewer words.
            "Det.limit_type": "max",
            "Det.limit_side_len": 1280,
        }
    )


def read(picture: np.ndarray) -> list[SeenWord]:
    height, width = picture.shape[:2]
    found = _engine()(picture, return_word_box=True, use_cls=False)
    words = []
    if not found.txts:  # a blank or unreadable picture
        return words
    for line, pieces in enumerate(found.word_results or ()):
        for text, sure, corners in pieces:
            if not text.strip():
                continue
            xs, ys = [c[0] for c in corners], [c[1] for c in corners]
            box = (
                min(xs) / width,
                min(ys) / height,
                max(xs) / width,
                max(ys) / height,
            )
            words.append(SeenWord(text.strip(), box, float(sure), line))
    return words


def ink_under(picture: np.ndarray, box: Box) -> float:
    """The share of a box that is clearly darker or lighter than its background."""
    height, width = picture.shape[:2]
    left, right = int(box[0] * width), int(box[2] * width) + 1
    top, bottom = int(box[1] * height), int(box[3] * height) + 1
    part = picture[max(0, top) : bottom, max(0, left) : right].mean(axis=2)
    if part.size == 0:
        return 0.0
    return float((np.abs(part - np.median(part)) > FAINT).mean())


def is_crossed(drawn: np.ndarray, box: Box) -> bool:
    """Does a stroke, such as a signature or the edge of a stamp, run through this place
    and out of it? A patch over the text ends cleanly. The line of a table is as wide as
    the box, so it doesn't count."""
    height, width = drawn.shape[:2]
    top, bottom = int(box[1] * height), int(box[3] * height) + 1
    grey = drawn[:, int(box[0] * width) : int(box[2] * width) + 1].mean(axis=2)
    if not grey[top:bottom].size:
        return False
    ink = np.abs(grey - np.median(grey[top:bottom])) > FAINT
    edge = max(3, round((bottom - top) * 0.15))
    for rows in (ink[max(0, top - edge) : top], ink[bottom : bottom + edge]):
        shares = rows.mean(axis=1)
        if shares.size and shares.min() > 0 and shares.max() < 0.6:
            return True
    return False
