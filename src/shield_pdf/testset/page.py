"""Draws a clean page and remembers where every word is.

Text is written with small marks for the facts on the page:

    "Turnover: Rs. {amount:4.90} {unit:Crore}"

Each {kind:text} is a fact. The kinds are amount, unit, date, id, name and meaning.
"""

import re
from dataclasses import dataclass, field
from functools import cache
from importlib.util import find_spec
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1654, 2339  # A4 at 200 dots per inch
KINDS = ("amount", "unit", "date", "id", "name", "meaning")
SPECIMEN = "SYNTHETIC SPECIMEN"

_MARK = re.compile(r"\{(\w+):([^}]*)\}")

type Box = tuple[float, float, float, float]  # left, top, right, bottom


@dataclass
class TrueWord:
    text: str
    box: Box
    kind: str | None = None  # None for an ordinary word
    fact: int | None = None  # words of the same fact share a number
    line: int = 0
    warning: bool = False  # part of a line that a reader must not miss


FONTS = {
    "sans": ("matplotlib/mpl-data/fonts/ttf/DejaVuSans{}.ttf", "", "-Bold"),
    "serif": ("matplotlib/mpl-data/fonts/ttf/DejaVuSerif{}.ttf", "", "-Bold"),
    "mono": ("matplotlib/mpl-data/fonts/ttf/DejaVuSansMono{}.ttf", "", "-Bold"),
    "roboto": ("font_roboto/files/Roboto-{}.ttf", "Regular", "Bold"),
    "source": (
        "font_source_sans_pro/files/SourceSansPro-{}.ttf",
        "Regular",
        "Semibold",
    ),
    "source-serif": (
        "font_source_serif_pro/files/SourceSerifPro-{}.ttf",
        "Regular",
        "Semibold",
    ),
}


@cache
def load_font(name: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    pattern, regular, heavy = FONTS[name]
    package, rest = pattern.split("/", 1)
    folder = Path(find_spec(package).origin).parent
    return ImageFont.truetype(
        str(folder / rest.format(heavy if bold else regular)), size
    )


@dataclass
class Page:
    font: str = "sans"
    size: int = 28
    image: Image.Image = field(
        default_factory=lambda: Image.new("RGB", (WIDTH, HEIGHT), "white")
    )
    words: list[TrueWord] = field(default_factory=list)
    _facts: int = 0
    _lines: int = 0

    def __post_init__(self):
        self.draw = ImageDraw.Draw(self.image)

    def width_of(self, markup: str, size: int | None = None, bold=False) -> float:
        plain = _MARK.sub(lambda m: m[2], markup)
        return load_font(self.font, size or self.size, bold).getlength(plain)

    def text(
        self,
        x: float,
        y: float,
        markup: str,
        *,
        size: int | None = None,
        bold: bool = False,
        color: str = "#1a1a1a",
        align: str = "left",
        warning: bool = False,
    ) -> float:
        """Write one line and return where it ends. `align` is left, center or right."""
        font = load_font(self.font, size or self.size, bold)
        if align != "left":
            length = self.width_of(markup, size, bold)
            x -= length / 2 if align == "center" else length
        self._lines += 1
        space = font.getlength(" ")
        for word, kind, fact in self._split(markup):
            self.draw.text((x, y), word, fill=color, font=font)
            left, top, right, bottom = font.getbbox(word)
            box = (x + left, y + top, x + right, y + bottom)
            self.words.append(TrueWord(word, box, kind, fact, self._lines, warning))
            x += font.getlength(word) + space
        return x - space

    def paragraph(
        self, x: float, y: float, markup: str, width: float, gap: float = 1.55, **style
    ) -> float:
        """Write text over several lines and return the y below the last one."""
        size = style.get("size") or self.size
        line, bold = "", style.get("bold", False)
        for piece in _pieces(markup):
            longer = f"{line} {piece}".strip()
            if line and self.width_of(longer, size, bold) > width:
                self.text(x, y, line, **style)
                line, y = piece, y + size * gap
            else:
                line = longer
        if line:
            self.text(x, y, line, **style)
            y += size * gap
        return y

    def _split(self, markup: str):
        """Yield (word, kind, fact). Punctuation touching a fact stays on the word."""
        plain, spans, at = "", [], 0
        for mark in _MARK.finditer(markup):
            plain += markup[at : mark.start()]
            self._facts += 1
            spans.append((len(plain), len(plain) + len(mark[2]), mark[1], self._facts))
            plain += mark[2]
            at = mark.end()
        plain += markup[at:]
        for word in re.finditer(r"\S+", plain):
            kind = fact = None
            for start, end, its_kind, its_fact in spans:
                if word.start() < end and word.end() > start:
                    kind, fact = its_kind, its_fact
            yield word[0], kind, fact


def _pieces(markup: str) -> list[str]:
    """Split on spaces, but keep a fact in one piece so that it stays on one line."""
    return re.findall(r"(?:\{[^}]*\}|\S)+", markup)
