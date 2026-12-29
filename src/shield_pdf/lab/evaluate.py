"""Prints and saves every score: python -m shield_pdf evaluate"""

import json
from collections.abc import Callable
from pathlib import Path

from shield_pdf import scoring
from shield_pdf.lab import scores
from shield_pdf.lab.examples import FileRead, collect
from shield_pdf.lab.scores import Outcome, count, show
from shield_pdf.report import Result
from shield_pdf.scan import scan
from shield_pdf.testset import build

NAMES = {
    "C1": "C1 amount",
    "C2": "C2 small amount",
    "C3": "C3 unit",
    "C4": "C4 date",
    "C5": "C5 ID",
    "C6": "C6 name",
    "C7": "C7 meaning",
    "C8": "C8 added line",
    "C9": "C9 missing line",
}


def simple_rule(answer: dict, read: FileRead, characters: int) -> Outcome:
    """The simple rule on its own: every large enough difference is "serious"."""
    rule = scoring.SizeRule(characters=characters)
    flagged = [e for e in read.examples if rule.score(e.clued)]
    hit = any(e.matters for e in flagged)
    return Outcome(
        answer=answer,
        result=Result.SERIOUS if flagged else Result.CLEAR,
        on_change=Result.SERIOUS if hit else None,
        serious_elsewhere=sum(not e.matters for e in flagged),
        asked=len(flagged),
    )


def report(outcomes: list[Outcome], unseen: bool = True) -> dict:
    """All the tables for one version of Shield."""
    changed = [o for o in outcomes if o.change]
    honest = [o for o in outcomes if not o.change]

    def rows(part, keys, of: Callable[[Outcome], str]) -> dict:
        return {
            key: {
                "serious": count([o for o in part if of(o) == key], _serious),
                "serious or needs a look": count(
                    [o for o in part if of(o) == key], lambda o: o.on_change
                ),
            }
            for key in keys
        }

    def honest_rows(keys, of) -> dict:
        return {
            key: {
                "false alarms": count(
                    [o for o in honest if of(o) == key],
                    lambda o: o.result is Result.SERIOUS,
                ),
                "needs a look": count(
                    [o for o in honest if of(o) == key],
                    lambda o: o.result is Result.LOOK,
                ),
            }
            for key in keys
        }

    kinds = sorted({o.answer["document"] for o in outcomes})
    qualities = ["good", "average", "poor"]
    data = {
        "overall": scores.summary(outcomes),
        "by change": rows(changed, NAMES, lambda o: o.change),
        "by document": rows(changed, kinds, lambda o: o.answer["document"]),
        "by quality": rows(changed, qualities, lambda o: o.answer["quality"]),
        "honest by document": honest_rows(kinds, lambda o: o.answer["document"]),
        "honest by quality": honest_rows(qualities, lambda o: o.answer["quality"]),
    }
    if unseen:
        new = [
            o
            for o in changed
            if o.change in build.UNSEEN_CHANGES
            or o.answer["document"] == build.UNSEEN_KIND
        ]
        data["never seen in training"] = {
            "serious": count(new, _serious),
            "serious or needs a look": count(new, lambda o: o.on_change),
        }
    return data


def _serious(o: Outcome) -> bool:
    return o.on_change is Result.SERIOUS


def versions() -> dict[str, Callable[[dict, FileRead], Outcome]]:
    def with_scorer(scorer):
        return lambda answer, read: scores.outcome(answer, read, scorer)

    return {
        "Simple rule on its own": lambda a, e: simple_rule(a, e, 2),
        "Shield with hand-written rules": with_scorer(scoring.HandRules()),
        "Shield with its model": with_scorer(scoring.load()),
    }


def score_files(folder: Path, answers: list[dict], save_as: Path, unseen=True) -> dict:
    found = collect(folder, answers)
    results = {}
    for name, judge in versions().items():
        outcomes = [judge(a, found[a["file"]]) for a in answers]
        results[name] = report(outcomes, unseen)
        print(f"\n=== {name}")
        for label, numbers in results[name]["overall"].items():
            print(f"  {label:<32}{show(*numbers)}")
    best = results["Shield with its model"]
    for title, table in best.items():
        if title == "overall":
            continue
        print(f"\n{title}")
        if "serious" in table:
            table = {"": table}
        for key, cells in table.items():
            text = "   ".join(f"{name}: {show(*c)}" for name, c in cells.items())
            print(f"  {NAMES.get(key, key):<22}{text}")
    save_as.parent.mkdir(exist_ok=True)
    save_as.write_text(
        json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print("\nSaved to", save_as)
    return results


def run() -> None:
    answers = [a for a in build.load_answers() if a["split"] == "test"]
    score_files(build.FOLDER, answers, Path("results/test.json"))


def blind(folder: Path) -> None:
    """The files and their answers.json come from someone who never saw this code."""
    answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
    save_as = Path(f"results/{folder.name}.json")
    score_files(folder, answers, save_as, unseen=False)


def hidden_orders(folder: Path) -> None:
    """The second feature: normal PDFs, some with an order that a person can't see."""
    answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
    rows = []
    for answer in answers:
        report = scan(folder / answer["file"])
        rows.append({**answer, "result": report.result.value})
        print(f"  {answer['file']:<16}{answer.get('how') or '-':<24}{report.result}")
    bad = [r for r in rows if r["hidden"]]
    good = [r for r in rows if not r["hidden"]]

    def how_many(part, *levels) -> tuple[int, int]:
        return sum(r["result"] in levels for r in part), len(part)

    data = {
        "hidden orders marked serious": how_many(bad, Result.SERIOUS),
        "hidden orders serious or needs a look": how_many(
            bad, Result.SERIOUS, Result.LOOK
        ),
        "honest files marked serious": how_many(good, Result.SERIOUS),
        "honest files that need a look": how_many(good, Result.LOOK),
    }
    for name, value in data.items():
        print(f"  {name:<40}{show(*value)}")
    text = json.dumps({**data, "rows": rows}, indent=1) + "\n"
    save_as = Path(f"results/{folder.name}.json")
    save_as.write_text(text, encoding="utf-8", newline="\n")
