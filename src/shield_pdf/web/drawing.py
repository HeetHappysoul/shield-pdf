"""Draws the two views of a page as HTML: what you see, and what the AI reads.

The right side writes the stored words at their real positions, so both sides line up.
All document text is escaped, because it comes from an untrusted file.
"""

import base64
import re
from functools import cache
from html import escape as escape_html
from pathlib import Path
from statistics import median

from shield_pdf.report import Finding, Report, Result
from shield_pdf.textlayer import Box
from shield_pdf.view import PageView

_LEVEL = {Result.CLEAR: "clear", Result.LOOK: "look", Result.SERIOUS: "serious"}

# Icons from Lucide (ISC licence).
_ICONS = {
    "clear": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "look": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "serious": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 '
    '0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "eye": '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 '
    '1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
    "text": '<path d="M15 5h6"/><path d="M15 12h6"/><path d="M3 19h18"/>'
    '<path d="m3 12 3.553-7.724a.5.5 0 0 1 .894 0L11 12"/><path d="M3.92 10h6.16"/>',
    "done": '<path d="M20 6 9 17l-5-5"/>',
    "skipped": '<path d="M5 12h14"/>',
    "failed": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
}


_COLOURS = {
    "clear": "#17603c",
    "look": "#7a4e00",
    "serious": "#a3182b",
    "done": "#17603c",
    "failed": "#a3182b",
    "skipped": "#51606e",
}


# Characters that a picture (SVG) can't hold. One of them would blank the whole view.
_BROKEN = re.compile(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def escape(text: str, quote: bool = True) -> str:
    """Make text from an untrusted file safe to show."""
    return escape_html(_BROKEN.sub("\ufffd", text), quote)


def image(svg: str, alt: str = "", css: str = "", size: int | None = None) -> str:
    """An SVG as an image. Nothing inside an image can run or load anything."""
    data = base64.b64encode(svg.encode()).decode()
    sized = f' width="{size}" height="{size}"' if size else ""
    return (
        f'<img class="{css}" alt="{escape(alt, quote=True)}"{sized} '
        f'src="data:image/svg+xml;base64,{data}">'
    )


def icon(name: str, size: int = 20) -> str:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{_COLOURS.get(name, "#17212b")}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round">{_ICONS[name]}</svg>'
    )
    return image(svg, css="icon", size=size)


@cache
def _font(family: str, file: str, weight: int) -> str:
    path = Path(__file__).with_name("fonts") / f"{file}.woff2"
    data = base64.b64encode(path.read_bytes()).decode()
    return (
        f'@font-face{{font-family:"{family}";font-weight:{weight};'
        f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
    )


@cache
def style() -> str:
    """The style sheet, with the fonts inside it so nothing is fetched from outside."""
    faces = "".join(
        _font(*face)
        for face in [
            ("Plex", "IBMPlexSans-Regular-Latin1", 400),
            ("Plex", "IBMPlexSans-Medium-Latin1", 500),
            ("Plex", "IBMPlexSans-SemiBold-Latin1", 600),
            ("Plex Mono", "IBMPlexMono-Medium-Latin1", 500),
        ]
    )
    css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
    return f"<style>{faces}{css}</style>"


def banner(report: Report) -> str:
    level = _LEVEL[report.result]
    return (
        f'<section class="banner {level}" role="status">{icon(level, 30)}<div>'
        f"<h2>{report.result.value}</h2><p>{escape(report.summary)}</p></div></section>"
    )


def pair(page: PageView, findings: list[Finding], focus: Finding | None = None) -> str:
    """Both views, side by side. With a focus they show only the part around it."""
    area = _around(focus.box, page) if focus else (0.0, 0.0, 1.0, 1.0)
    marks = [focus] if focus else [f for f in findings if f.page == page.number]
    seen = _frame(page, area, marks, _picture(page), "The page")
    stored = _frame(page, area, marks, _words(page, marks), "The text layer")
    captions = ("", "")
    if focus:
        captions = (
            _caption(focus.with_unit(focus.on_page), focus, "Nothing is printed here"),
            _caption(focus.with_unit(focus.stored), focus, "Nothing is stored here"),
        )
    return (
        f'<div class="pair"><figure><figcaption>{icon("eye")}What you see</figcaption>'
        f"{seen}{captions[0]}</figure><figure><figcaption>{icon('text')}"
        f"What the AI reads</figcaption>{stored}{captions[1]}</figure></div>"
    )


def _caption(text: str, focus: Finding, nothing: str) -> str:
    level = _LEVEL[focus.level]
    if not text:
        return f'<p class="value none">{nothing}</p>'
    short = text if len(text) <= 120 else text[:117] + "..."
    return f'<p class="value {level}">{escape(short)}</p>'


def _around(box: Box, page: PageView) -> Box:
    """The part of the page to show: a strip around the finding."""
    wide = max(0.46, box[2] - box[0] + 0.1)
    wide = min(1.0, wide)
    tall = max(0.13, box[3] - box[1] + 0.05) * page.width / page.height * 1.41
    tall = min(1.0, tall)
    left = min(max(0.0, (box[0] + box[2] - wide) / 2), 1.0 - wide)
    top = min(max(0.0, (box[1] + box[3] - tall) / 2), 1.0 - tall)
    return left, top, left + wide, top + tall


def _frame(page: PageView, area: Box, marks: list[Finding], inside, name: str) -> str:
    w, h = page.width, page.height
    view = (
        f"{area[0] * w:.0f} {area[1] * h:.0f} "
        f"{(area[2] - area[0]) * w:.0f} {(area[3] - area[1]) * h:.0f}"
    )
    boxes = ""
    for mark in marks:
        left, top, right, bottom = mark.box
        boxes += (
            f'<rect fill="none" stroke-width="4" {_STROKE[_LEVEL[mark.level]]} '
            f'x="{left * w - 7:.0f}" '
            f'y="{top * h - 6:.0f}" width="{(right - left) * w + 14:.0f}" '
            f'height="{(bottom - top) * h + 12:.0f}" rx="4"/>'
        )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" '
        f'width="{(area[2] - area[0]) * w:.0f}" height="{(area[3] - area[1]) * h:.0f}">'
        f"{inside}{boxes}</svg>"
    )
    marked = f", {len(marks)} marked" if marks else ""
    return image(svg, alt=f"{name}, page {page.number}{marked}", css="page")


_STROKE = {
    "serious": f'stroke="{_COLOURS["serious"]}"',
    "look": f'stroke="{_COLOURS["look"]}" stroke-dasharray="10 6"',
}


def _picture(page: PageView) -> str:
    return (
        f'<image href="data:image/jpeg;base64,{page.jpeg}" width="{page.width}" '
        f'height="{page.height}"/>'
    )


def _words(page: PageView, marks: list[Finding]) -> str:
    w, h = page.width, page.height
    heights = [(box[3] - box[1]) * h for _, box in page.words] or [16.0]
    usual = max(6.0, median(heights) * 1.25)
    drawn = [
        f"<style>{_font('Plex', 'IBMPlexSans-Medium-Latin1', 500)}"
        'text{font-family:"Plex",sans-serif;fill:#33414e}</style>'
        f'<rect width="{w}" height="{h}" fill="#fff"/>'
    ]
    for text, box in page.words:
        size = max(6.0, min((box[3] - box[1]) * h * 1.15, 1.6 * usual))
        if abs(size / usual - 1) < 0.35:
            size = usual  # words such as "on" and "(Rs.)" have boxes of other heights
        wide = max(1.0, (box[2] - box[0]) * w)
        level = next((_LEVEL[m.level] for m in marks if _inside(box, m.box)), "")
        colour = f'style="fill:{_COLOURS[level]}" ' if level else ""
        drawn.append(
            f'<text {colour}x="{box[0] * w:.1f}" '
            f'y="{box[3] * h - size * 0.1:.1f}" font-size="{size:.1f}" '
            f'textLength="{wide:.1f}" lengthAdjust="spacingAndGlyphs">'
            f"{escape(text)}</text>"
        )
    return "".join(drawn)


def _inside(word: Box, mark: Box) -> bool:
    x, y = (word[0] + word[2]) / 2, (word[1] + word[3]) / 2
    return mark[0] - 0.01 < x < mark[2] + 0.01 and mark[1] - 0.005 < y < mark[3] + 0.005


def checks(report: Report) -> str:
    words = {"done": "Done", "skipped": "Not done", "failed": "Failed"}
    rows = "".join(
        f'<li class="{c.status}">{icon(c.status, 18)}<span><b>{words[c.status]}</b> '
        f"{escape(c.name)}<small>{escape(c.note)}</small></span></li>"
        for c in report.checks
    )
    return f'<ul class="checks">{rows}</ul>'
