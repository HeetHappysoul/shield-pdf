"""Trains the model and picks the cut-offs: python -m shield_pdf train

It learns from our own training and validation files and from the blind sets that were
already used. Those can't give a fair score any more, so they are free to learn from.
Every candidate is compared on files that it did not learn from: the files are split
into five parts, and each part is scored by a model trained on the other four.

The order is: hand-written rules, logistic regression, then boosted trees. The test
files, the real scans and any new blind set are never used here.
"""

import json
import os
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from shield_pdf import scoring, slips
from shield_pdf.clues import CLUES, Clued, letters
from shield_pdf.lab import logreg, scores
from shield_pdf.lab.examples import FileRead, collect
from shield_pdf.match import plain
from shield_pdf.testset import build

SEED = 0
FOLDS = 5
RESULTS = Path("results/validation.json")
STRENGTH = 0.001  # how strongly large weights are held back

# The PDFs of the used blind sets are too large for Git. See blind/README.md.
USED_BLIND = Path(os.environ.get("SHIELD_BLIND", "../shield-blind"))
USED_SETS = ("blind-1", "blind-2")
BLIND_WEIGHT = 3  # they are few, but someone else wrote them, so they count more

# How the cut-offs are chosen: on the used blind files, each scored by a model that
# didn't learn from it.
MOST_ALARMS = 0.10  # at most this share of honest files may be marked "serious"
MOST_LOOKS = 0.33  # at most this share may be sent to a person

SLIP = list(CLUES).index("usual_slip")


@dataclass(frozen=True)
class Trees(scoring.Scorer):
    model: object = field(default=None, compare=False)

    def score(self, clued: Clued) -> float:
        return self.score_many([clued])[0]

    def score_many(self, many: list[Clued]) -> list[float]:
        if not many:
            return []
        table = np.array([clued.values for clued in many])
        return [float(p) for p in self.model.predict_proba(table)[:, 1]]


@dataclass(frozen=True)
class Rows:
    """Every difference as one row of numbers, with its answer."""

    clues: np.ndarray
    answers: np.ndarray
    repeat: np.ndarray  # how many times the model sees this row
    swaps: list  # the swapped digits, if that is all that differs
    clear: np.ndarray  # both readings of the picture agree

    def part(self, keep: np.ndarray) -> "Rows":
        swaps = [s for s, k in zip(self.swaps, keep, strict=True) if k]
        columns = (self.clues, self.answers, self.repeat, self.clear)
        clues, answers, repeat, clear = (c[keep] for c in columns)
        return Rows(clues, answers, repeat, swaps, clear)

    def slips(self) -> dict[str, float]:
        """Counted on honest differences only."""
        honest = self.clear & (self.answers == 0)
        return slips.count(s for s, h in zip(self.swaps, honest, strict=True) if h)

    def with_slips(self, counts: dict[str, float]) -> np.ndarray:
        clues = self.clues.copy()
        clues[:, SLIP] = [slips.how_usual(s, counts) for s in self.swaps]
        return clues

    def lesson(self, counts: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
        """What a model learns from: the clues and the answers."""
        clues = np.repeat(self.with_slips(counts), self.repeat, axis=0)
        return clues, np.repeat(self.answers, self.repeat)


def rows_of(examples: Iterable) -> Rows:
    clues, answers, repeat, swaps, clear = [], [], [], [], []
    for e in examples:
        d = e.clued.difference
        changed = d.kind == "changed"
        clues.append(e.clued.values)
        answers.append(e.matters)
        repeat.append(BLIND_WEIGHT if e.base.startswith("blind") else 1)
        swaps.append(
            slips.digit_swaps(letters(d.stored), letters(d.seen)) if changed else None
        )
        clear.append(plain(d.second) == plain(d.seen))
    return Rows(
        np.array(clues, float),
        np.array(answers, float),
        np.array(repeat, int),
        swaps,
        np.array(clear, bool),
    )


def once(examples: list) -> np.ndarray:
    """Twins repeat the honest mistakes of their base, so each counts once."""
    seen, keep = set(), []
    for e in examples:
        d = e.clued.difference
        key = (e.base, d.stored, d.seen, d.box)
        keep.append(key not in seen)
        seen.add(key)
    return np.array(keep, bool)


def fit_numpy(clues, answers) -> scoring.Logistic:
    scaled, middle, spread = logreg.standardise(clues)
    weights, bias, _ = logreg.train(scaled, answers, STRENGTH)
    return _logistic("logistic regression (NumPy)", weights, bias, middle, spread)


def fit_sklearn(clues, answers) -> scoring.Logistic:
    scaled, middle, spread = logreg.standardise(clues)
    # scikit-learn adds up the loss instead of averaging it, so alpha is n times larger.
    model = LogisticRegression(alpha=STRENGTH * len(answers), max_iter=5000, tol=1e-8)
    model.fit(scaled, answers)
    return _logistic(
        "logistic regression", model.coef_[0], model.intercept_[0], middle, spread
    )


def _logistic(name, weights, bias, middle, spread) -> scoring.Logistic:
    return scoring.Logistic(
        name=name,
        cutoffs=(0.5, 0.5),
        weights=tuple(float(w) for w in weights),
        bias=float(bias),
        middle=tuple(float(m) for m in middle),
        spread=tuple(float(s) for s in spread),
    )


def fit_trees(clues, answers) -> Trees:
    model = HistGradientBoostingClassifier(
        max_iter=150, learning_rate=0.06, max_leaf_nodes=12, random_state=SEED
    )
    return Trees("boosted trees", (0.5, 0.5), model.fit(clues, answers))


def predict(scorer: scoring.Scorer, clues: np.ndarray) -> np.ndarray:
    if isinstance(scorer, Trees):
        return scorer.model.predict_proba(clues)[:, 1]
    scaled = (clues - np.array(scorer.middle)) / np.array(scorer.spread)
    return logreg.predict(scaled, np.array(scorer.weights), scorer.bias)


def unseen_scores(fit: Callable, rows: Rows, fold, first, dice=None) -> np.ndarray:
    """A score for every row, from a model that did not learn from its page. With
    `dice` the answers are shuffled first, which must end near 0.5."""
    result = np.zeros(len(rows.answers))
    for number in range(FOLDS):
        learn, test = rows.part((fold != number) & first), rows.part(fold == number)
        counts = learn.slips()
        if dice:
            learn = replace(learn, answers=dice.permutation(learn.answers))
        model = fit(*learn.lesson(counts))
        result[fold == number] = predict(model, test.with_slips(counts))
    return result


def choose_cutoffs(quick: "_Known", answers: list[dict], found) -> tuple[float, float]:
    """The lowest cut-offs that keep the promises about honest files."""

    def honest(look, serious) -> tuple[float, float]:
        trial = replace(quick, cutoffs=(look, serious))
        s = scores.summary(
            [scores.outcome(a, found[a["file"]], trial) for a in answers]
        )
        names = ("false alarms on honest files", "needs a look on honest files")
        return tuple(s[n][0] / s[n][1] for n in names)

    grid = [round(float(x), 2) for x in np.arange(0.02, 1.0, 0.02)]
    serious = next((c for c in grid if honest(c, c)[0] <= MOST_ALARMS), grid[-1])
    calm = (c for c in grid if c < serious and honest(c, serious)[1] <= MOST_LOOKS)
    return next(calm, serious), serious


@dataclass(frozen=True)
class _Known(scoring.Scorer):
    known: dict = field(default_factory=dict, compare=False)

    def score(self, clued: Clued) -> float:
        return self.known[id(clued)]


def save(scorer: scoring.Logistic, about: dict) -> None:
    data = {
        "name": scorer.name,
        "clues": list(CLUES),
        "weights": scorer.weights,
        "bias": scorer.bias,
        "middle": scorer.middle,
        "spread": scorer.spread,
        "cutoffs": scorer.cutoffs,
        "about": about,
    }
    text = json.dumps(data, indent=1) + "\n"
    scoring.MODEL_FILE.write_text(text, encoding="utf-8", newline="\n")
    scoring.load.cache_clear()


def run() -> None:
    answers = [a for a in build.load_answers() if a["split"] != "test"]
    found = collect(build.FOLDER, answers)
    for name in USED_SETS:
        folder = USED_BLIND / name
        more = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
        for file, read in collect(folder, more).items():
            examples = [replace(e, base=f"{name}/{e.base}") for e in read.examples]
            found[f"{name}/{file}"] = replace(read, examples=examples)
        answers += [{**a, "file": f"{name}/{a['file']}"} for a in more]
    fit_all(answers, found)


def fit_all(answers: list[dict], found: dict[str, FileRead]) -> None:
    examples = [e for a in answers for e in found[a["file"]].examples]
    rows, first = rows_of(examples), once(examples)
    bases = sorted({e.base for e in examples})
    places = np.random.default_rng(SEED).permutation(len(bases)) % FOLDS
    fold_of = dict(zip(bases, places, strict=True))
    fold = np.array([fold_of[e.base] for e in examples])
    everything = rows.part(first)
    matter = everything.answers
    print(f"{len(matter)} differences, {matter.sum():.0f} of them matter.")

    dice = np.random.default_rng(SEED)
    tries = [unseen_scores(fit_sklearn, rows, fold, first, dice) for _ in range(20)]
    luck = [roc_auc_score(rows.answers, t) for t in tries]
    chance = sum(luck) / len(luck)
    print(f"Trained on shuffled answers, average of {len(luck)}: {chance:.2f}")

    blind = [a for a in answers if a["split"] == "blind"]
    parts = {
        "validation": [a for a in answers if a["split"] == "validation"],
        **{s: [a for a in blind if a["file"].startswith(s)] for s in USED_SETS},
    }
    results, chosen = {}, None
    for name, fit in (
        ("hand-written rules", None),
        ("logistic regression", fit_sklearn),
        ("boosted trees", fit_trees),
    ):
        started = time.perf_counter()
        if fit:
            unseen = unseen_scores(fit, rows, fold, first)
            rank = float(roc_auc_score(rows.answers, unseen))
            known = {
                id(e.clued): float(s) for e, s in zip(examples, unseen, strict=True)
            }
            scorer = _Known(name, (0.5, 0.5), known)
            scorer = replace(scorer, cutoffs=choose_cutoffs(scorer, blind, found))
        else:
            rank, scorer = None, scoring.HandRules()
        results[name] = {"ranking": rank, "cutoffs": scorer.cutoffs}
        print(f"\n{name}: cut-offs {scorer.cutoffs}, ranking {rank}")
        for part, some in parts.items():
            outcomes = [scores.outcome(a, found[a["file"]], scorer) for a in some]
            results[name][part] = scores.summary(outcomes)
            print(f"  {part}")
            for label, numbers in results[name][part].items():
                print(f"    {label:<32}{scores.show(*numbers)}")
        print(f"  ({time.perf_counter() - started:.0f} s)")
        if fit is fit_sklearn:
            chosen = scorer.cutoffs

    counts = everything.slips()
    lesson = everything.lesson(counts)
    final, by_hand = fit_sklearn(*lesson), fit_numpy(*lesson)
    gap = max(abs(a - b) for a, b in zip(by_hand.weights, final.weights, strict=True))
    print(f"\nLargest gap between the NumPy and scikit-learn weights: {gap:.5f}")
    print("Weights, largest first (clues are on the same scale):")
    order = sorted(zip(CLUES, final.weights, strict=True), key=lambda x: -abs(x[1]))
    for name, weight in order:
        print(f"  {weight:+.2f}  {name:<20} {CLUES[name]}")
    about = {
        "test set version": build.VERSION,
        "also learned from": list(USED_SETS),
        "seed": SEED,
        "strength": STRENGTH,
        "training differences": len(matter),
        "that matter": int(matter.sum()),
        "most false alarms on honest files": MOST_ALARMS,
        "most looks on honest files": MOST_LOOKS,
        "gap to the NumPy version": round(gap, 6),
        "shuffled answers, average ranking": round(chance, 3),
    }
    slips.save(counts, "Counted on honest differences in the training files")
    save(replace(final, cutoffs=chosen), about)
    RESULTS.parent.mkdir(exist_ok=True)
    text = json.dumps({"about": about, "models": results}, indent=1) + "\n"
    RESULTS.write_text(text, encoding="utf-8", newline="\n")
