"""Counts how often Shield is right, for whole files."""

import math
from collections.abc import Iterable
from dataclasses import dataclass

from shield_pdf import decide
from shield_pdf.lab.examples import FileRead, is_the_change
from shield_pdf.report import Result
from shield_pdf.scoring import Scorer


@dataclass(frozen=True)
class Outcome:
    """What Shield said about one file, next to the truth."""

    answer: dict
    result: Result
    on_change: Result | None  # the level of the finding that sits on the change
    serious_elsewhere: int  # serious findings that are not the change
    asked: int  # places a person is asked to look at

    @property
    def change(self) -> str | None:
        return self.answer["change"]["kind"] if self.answer["change"] else None


def outcome(answer: dict, read: FileRead, scorer: Scorer) -> Outcome:
    findings = []
    if page := decide.judge_page(read.comparison, 1):
        findings.append((page, False))
    for example in read.examples:
        found = decide.judge(
            example.clued,
            scorer.score(example.clued),
            scorer.cutoffs,
            page=1,
            share=read.comparison.share,
        )
        if found:
            hit = is_the_change(example.clued, answer["change"])
            findings.append((found, hit))
    hits = [found.level for found, hit in findings if hit]
    return Outcome(
        answer=answer,
        result=decide.overall([found for found, _ in findings], False),
        on_change=(
            Result.SERIOUS if Result.SERIOUS in hits else Result.LOOK if hits else None
        ),
        serious_elsewhere=sum(
            found.level is Result.SERIOUS and not hit for found, hit in findings
        ),
        asked=len(findings),
    )


def count(outcomes: Iterable[Outcome], test) -> tuple[int, int]:
    outcomes = list(outcomes)
    return sum(bool(test(o)) for o in outcomes), len(outcomes)


def summary(outcomes: list[Outcome]) -> dict[str, tuple[int, int]]:
    changed = [o for o in outcomes if o.change]
    honest = [o for o in outcomes if not o.change]
    marked = [o for o in changed if o.result is Result.SERIOUS]
    return {
        "caught as serious": count(changed, lambda o: o.on_change is Result.SERIOUS),
        "caught or sent to a person": count(changed, lambda o: o.on_change),
        "right place marked": count(marked, lambda o: o.on_change is Result.SERIOUS),
        "false alarms on honest files": count(
            honest, lambda o: o.result is Result.SERIOUS
        ),
        "needs a look on honest files": count(
            honest, lambda o: o.result is Result.LOOK
        ),
    }


def wilson(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """The range that the true rate is likely in (95%), given a small sample."""
    if not total:
        return 0.0, 1.0
    share = hits / total
    middle = (share + z * z / (2 * total)) / (1 + z * z / total)
    half = (
        z
        * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
        / (1 + z * z / total)
    )
    return max(0.0, middle - half), min(1.0, middle + half)


def show(hits: int, total: int) -> str:
    if not total:
        return "-"
    low, high = wilson(hits, total)
    return f"{hits} of {total} ({100 * low:.0f}-{100 * high:.0f}%)"
