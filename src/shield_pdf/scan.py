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
        if report.kind == "scan-with-text":
            clued, comparison = differences(page, words)
            report.compared = comparison.places
            if found := decide.judge_page(comparison, number):
                findings.append(found)
            for item in clued:
                score = scorer.score(item)
                found = decide.judge(
                    item, score, scorer.cutoffs, number, comparison.share
                )
                if found:
                    findings.append(found)
                else:
                    report.harmless += 1
        elif report.kind == "normal" and words:
            drawn = picture.draw(page, picture.SIZES[0])
            findings += hidden.find(words, drawn, number)
        elif report.kind == "scan-without-text":
            failed.append(f"page {number} has no text layer to compare.")
        report.seconds = round(time.perf_counter() - started, 2)
        pages.append(report)
    if not any_text and not failed:
        failed.append("there is no text in this file.")
    findings.sort(key=lambda f: (f.level is not Result.SERIOUS, -(f.score or 1)))
    result = decide.overall(findings, bool(failed))
    return Report(
        file=name,
        result=result,
        summary=decide.summary(
            result, findings, failed, any(p.compared for p in pages)
        ),
        findings=findings,
        checks=_checks(pages, failed),
        pages=pages,
        model=scorer.name,
    )


def differences(page, words) -> tuple[list[Clued], match.Comparison]:
    """Every difference on a scanned page, with its clues."""
    pictures = [picture.draw(page, size) for size in picture.SIZES]
    first, second = (picture.read(p) for p in pictures)
    return clue_up(match.compare(words, first, second), pictures[0])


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
    scans = [p for p in pages if p.kind == "scan-with-text"]
    normal = [p for p in pages if p.kind == "normal"]
    compare = Check(name="Compare each scan with its text layer", status="skipped")
    if failed:
        compare.status, compare.note = "failed", " ".join(failed).capitalize()
    elif scans:
        places = sum(p.compared for p in scans)
        compare.status = "done"
        compare.note = f"{places} places on {len(scans)} page{'s' * (len(scans) > 1)}."
    else:
        compare.note = "No scanned pages with a text layer."
    orders = Check(name="Look for hidden orders to an AI", status="done")
    if not scans and not normal:
        orders.status, orders.note = "skipped", "There is no stored text."
    never = Check(
        name="Prove that the document is genuine",
        status="skipped",
        note="Shield can't do this.",
    )
    return [compare, orders, never]
