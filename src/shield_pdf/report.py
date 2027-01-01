"""The shape of a result. The same data becomes the page, the JSON and the text."""

from enum import StrEnum

from pydantic import BaseModel

from shield_pdf.textlayer import Box


class Result(StrEnum):
    CLEAR = "No mismatch found"
    LOOK = "Needs a look"
    SERIOUS = "Serious mismatch"


class Finding(BaseModel):
    page: int
    level: Result
    what: str  # changed, added, missing or hidden
    kind: str  # amount, unit, date, id, name, meaning or text
    on_page: str
    stored: str
    unit: str = ""  # the word after an amount, such as "Cr", when both layers have it
    reason: str
    box: Box  # left, top, right, bottom, as shares of the page
    score: float | None = None  # the model's score, if it looked at this one

    def with_unit(self, text: str) -> str:
        return f"{text} {self.unit}" if text and self.unit else text


class Check(BaseModel):
    name: str
    status: str  # done, skipped or failed
    note: str = ""


class PageReport(BaseModel):
    number: int
    kind: str
    compared: int = 0  # places compared
    harmless: int = 0  # differences judged to be honest OCR mistakes
    only_seen: int = 0  # words in a normal page's logos, charts and other pictures
    slanted: int = 0  # words that aren't level, so they weren't compared
    seconds: float = 0.0


class Report(BaseModel):
    file: str
    result: Result
    summary: str
    findings: list[Finding]
    checks: list[Check]
    pages: list[PageReport]
    model: str  # which model scored the differences

    def as_text(self) -> str:
        mark = {Result.CLEAR: "[ok]", Result.LOOK: "[?]", Result.SERIOUS: "[!]"}
        lines = [f"{mark[self.result]} {self.result.value}: {self.file}", self.summary]
        for found in self.findings:
            place = ", ".join(f"{100 * v:.0f}%" for v in found.box[:2])
            lines += [
                "",
                f"{mark[found.level]} Page {found.page}, {found.kind}, at {place}",
                f"    On the page:  {found.with_unit(found.on_page) or '(nothing)'}",
                f"    An AI reads:  {found.with_unit(found.stored) or '(nothing)'}",
                f"    Why:          {found.reason}",
            ]
        lines += ["", "Checks:"]
        for check in self.checks:
            lines.append(f"  {check.status:<8}{check.name}. {check.note}".rstrip())
        lines.append("Shield compares two layers. It can't tell if a file is genuine.")
        return "\n".join(lines)
