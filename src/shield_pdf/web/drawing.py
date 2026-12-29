"""Draws the two views of a page as HTML: what you see, and what the AI reads.

The right side writes the stored words at their real positions, so both sides line up.
All document text is escaped, because it comes from an untrusted file.
"""

import base64
from functools import cache
from html import escape
from pathlib import Path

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


def icon(name: str, size: int = 20) -> str:
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICONS[name]}</svg>'
    )


@cache
def style() -> str:
    """The style sheet, with the fonts inside it so nothing is fetched from outside."""
    faces = ""
    folder = Path(__file__).with_name("fonts")
    for family, file, weight in [
        ("Plex", "IBMPlexSans-Regular-Latin1", 400),
        ("Plex", "IBMPlexSans-Medium-Latin1", 500),
        ("Plex", "IBMPlexSans-SemiBold-Latin1", 600),
        ("Plex Mono", "IBMPlexMono-Medium-Latin1", 500),
    ]:
        data = base64.b64encode((folder / f"{file}.woff2").read_bytes()).decode()
        faces += (
            f'@font-face{{font-family:"{family}";font-weight:{weight};'
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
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
    seen = _frame(page, area, marks, _picture(page))
    stored = _frame(page, area, marks, _words(page, marks))
    captions = ("", "")
    if focus:
        captions = (
            _caption(focus.on_page, focus, "Nothing is printed here"),
            _caption(focus.stored, focus, "Nothing is stored here"),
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


def _frame(page: PageView, area: Box, marks: list[Finding], inside: str) -> str:
    w, h = page.width, page.height
    view = (
        f"{area[0] * w:.0f} {area[1] * h:.0f} "
        f"{(area[2] - area[0]) * w:.0f} {(area[3] - area[1]) * h:.0f}"
    )
    boxes = ""
    for mark in marks:
        left, top, right, bottom = mark.box
        boxes += (
            f'<rect class="mark {_LEVEL[mark.level]}" x="{left * w - 7:.0f}" '
            f'y="{top * h - 6:.0f}" width="{(right - left) * w + 14:.0f}" '
            f'height="{(bottom - top) * h + 12:.0f}" rx="4"/>'
        )
    return (
        f'<svg class="page" viewBox="{view}" role="img" '
        f'aria-label="Page {page.number}">{inside}{boxes}</svg>'
    )


def _picture(page: PageView) -> str:
    return (
        f'<image href="data:image/jpeg;base64,{page.jpeg}" width="{page.width}" '
        f'height="{page.height}"/>'
    )


def _words(page: PageView, marks: list[Finding]) -> str:
    w, h = page.width, page.height
    drawn = [f'<rect width="{w}" height="{h}" fill="#fff"/>']
    for text, box in page.words:
        size = max(6.0, (box[3] - box[1]) * h * 1.15)
        wide = max(1.0, (box[2] - box[0]) * w)
        level = next((_LEVEL[m.level] for m in marks if _inside(box, m.box)), "")
        drawn.append(
            f'<text class="stored {level}" x="{box[0] * w:.1f}" '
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
