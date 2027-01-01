"""Runs all the steps on one file and builds the report."""

import time
from pathlib import Path

from pypdfium2 import PdfiumError

from shield_pdf import decide, hidden, match, picture, scoring, textlayer
from shield_pdf.clues import Clued, clues_for
from shield_pdf.opening import CannotCheck, open_pdf
from shield_pdf.report import Check, Finding, PageReport, Report, Result


def scan(path: Path, scorer: scoring.Scorer | None = None) -> Report:
    scorer = scorer or scoring.default()
    try:
        with open_pdf(path) as document:
            return _scan_pages(path.name, document, scorer)
    except CannotCheck as problem:
        return Report(
            file=path.name,
            result=Result.LOOK,
            summary=f"Shield couldn't check this file. {problem}",
            findings=[],
            checks=[Check(name="Open the file", status="failed", note=str(problem))],
            pages=[],
            model=scorer.name,
        )


def _scan_pages(name: str, document, scorer: scoring.Scorer) -> Report:
    findings: list[Finding] = []
    pages: list[PageReport] = []
    failed: list[str] = []
    any_text = False
    for number, page in enumerate(document, start=1):
        started = time.perf_counter()
        try:
            words = textlayer.stored_words(page)
        except PdfiumError:
            failed.append(f"page {number} is damaged.")
            continue
        any_text = any_text or bool(words)
        report = PageReport(number=number, kind=textlayer.page_kind(page, words))
        if report.kind == "scan-without-text":
            failed.append(f"page {number} has no text layer to compare.")
        elif words:
            findings += _check_page(page, words, report, scorer)
            if report.compared <= report.slanted:
                failed.append(f"page {number} has too little level text to compare.")
        report.seconds = round(time.perf_counter() - started, 2)
        pages.append(report)
    if not any_text and not failed:
        failed.append("there is no text in this file.")
    findings.sort(key=lambda f: (f.level is not Result.SERIOUS, -(f.score or 1)))
    result = decide.overall(findings, bool(failed))
    return Report(
        file=name,
        result=result,
        summary=decide.summary(result, findings, failed),
        findings=findings,
        checks=_checks(pages, failed),
        pages=pages,
        model=scorer.name,
    )


def _check_page(page, words, report: PageReport, scorer) -> list[Finding]:
    findings, hiding, typed = [], [], report.kind == "normal"
    if typed:
        drawn = picture.draw(page, picture.SIZES[0])
        hiding = hidden.find(words, drawn, report.number)
        report.slanted = sum(not w.is_level for w in words)
        words = [w for w in words if w.is_level and not hidden.off_page(w)]
    clued, comparison = differences(page, words, typed)
    report.compared, report.only_seen = comparison.places, comparison.only_seen
    level = report.compared > report.slanted  # OCR reads scraps of slanted text
    if level and (found := decide.judge_page(comparison, report.number)):
        findings.append(found)
    for item in clued:
        found = decide.judge(
            item, scorer.score(item), scorer.cutoffs, report.number, comparison.share
        )
        if typed:
            crossed = picture.is_crossed(drawn, item.difference.box)
            found = decide.on_normal_page(found, item, report.number, crossed)
        if not found:
            report.harmless += 1
        elif not any(found.stored and found.stored in h.stored for h in hiding):
            findings.append(found)
    return hiding + findings


def differences(page, words, typed=False) -> tuple[list[Clued], match.Comparison]:
    """Every difference between the page and its stored text, with its clues."""

    def look(size: int):
        drawn = picture.draw(page, size)
        return picture.without_faint(drawn, [w.box for w in words]) if typed else drawn

    drawn = look(picture.SIZES[0])
    first = picture.read(drawn)
    comparison = match.compare(words, first, [], typed)
    if comparison.differences:  # only then is a second reading of any use
        second = picture.read(look(picture.SIZES[1]))
        comparison = match.compare(words, first, second, typed)
    return clue_up(comparison, drawn)


def clue_up(comparison, drawn) -> tuple[list[Clued], match.Comparison]:
    changed = sum(d.kind == "changed" for d in comparison.differences)
    clued = [
        clues_for(
            d,
            picture.ink_under(drawn, d.box),
            nearby=changed - (d.kind == "changed"),
        )
        for d in comparison.differences
    ]
    return clued, comparison


def _checks(pages: list[PageReport], failed: list[str]) -> list[Check]:
    compared = [p for p in pages if p.compared]
    compare = Check(name="Compare each page with its stored text", status="skipped")
    if failed:
        compare.status, compare.note = "failed", " ".join(failed).capitalize()
    elif compared:
        compare.status = "done"
        compare.note = _what_was_compared(compared)
    else:
        compare.note = "There was nothing to compare."
    orders = Check(name="Look for hidden orders to an AI", status="done")
    if all(p.kind == "scan-without-text" for p in pages):
        orders.status, orders.note = "skipped", "There is no stored text."
    never = Check(
        name="Prove that the document is genuine",
        status="skipped",
        note="Shield can't do this.",
    )
    return [compare, orders, never]


def _what_was_compared(pages: list[PageReport]) -> str:
    places, many = sum(p.compared for p in pages), "s" * (len(pages) > 1)
    note = f"{places} places on {len(pages)} page{many}."
    if only := sum(p.only_seen for p in pages):
        note += f" {only} printed words are not stored, as in logos and charts."
    if slanted := sum(p.slanted for p in pages):
        note += f" {slanted} slanted words were not compared."
    return note
