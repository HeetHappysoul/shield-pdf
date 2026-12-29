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


@dataclass(frozen=True)
class SeenWord:
    text: str
    box: Box
    sure: float  # 0 to 1, how sure the OCR is
    line: int


def draw(page: pdfium.PdfPage, longest: int) -> np.ndarray:
    """The page as a person sees it, as a height x width x 3 array of colours."""
    return page.render(scale=longest / max(page.get_size())).to_numpy()[:, :, :3]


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


def ink_under(picture: np.ndarray, box: Box, contrast: int = 30) -> float:
    """The share of a box that is clearly darker or lighter than its background."""
    height, width = picture.shape[:2]
    left, right = int(box[0] * width), int(box[2] * width) + 1
    top, bottom = int(box[1] * height), int(box[3] * height) + 1
    part = picture[max(0, top) : bottom, max(0, left) : right].mean(axis=2)
    if part.size == 0:
        return 0.0
    return float((np.abs(part - np.median(part)) > contrast).mean())
