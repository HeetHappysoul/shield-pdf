"""Trains the model and picks the cut-offs: python -m shield_pdf train

The order is: a simple rule, logistic regression, then boosted trees. The simplest
one that wins on the validation files is kept. The test files are never used here.
"""

import json
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from shield_pdf import scoring
from shield_pdf.clues import CLUES, Clued
from shield_pdf.lab import logreg, scores
from shield_pdf.lab.examples import FileRead, collect
from shield_pdf.testset import build

SEED = 0
RESULTS = Path("results/validation.json")
STRENGTH = 0.001  # how strongly large weights are held back

# How the cut-offs are chosen, on the validation files only. A false alarm on an honest
# file costs as much as this many missed "serious" marks. A fixed limit on false alarms
# was tried first, but it could land on a cliff, where a small step halves the catches.
COST_OF_FALSE_ALARM = 5
MOST_LOOKS = 0.15  # at most this share of honest files may be sent to a person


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


def table(found: dict[str, FileRead]) -> tuple[np.ndarray, np.ndarray]:
    """All differences as rows. Twins repeat the honest mistakes of their base, so
    each of those is counted once."""
    rows, answers, seen = [], [], set()
    for read in found.values():
        for e in read.examples:
            d = e.clued.difference
            key = (e.base, d.stored, d.seen, d.box)
            if key in seen:
                continue
            seen.add(key)
            rows.append(e.clued.values)
            answers.append(e.matters)
    return np.array(rows, dtype=float), np.array(answers, dtype=float)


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


def ranking(scorer: scoring.Scorer, clues, answers) -> float:
    """How well the scores sort changes above honest mistakes. 0.5 is guessing."""
    if isinstance(scorer, Trees):
        guess = scorer.model.predict_proba(clues)[:, 1]
    else:
        scaled = (clues - np.array(scorer.middle)) / np.array(scorer.spread)
        guess = logreg.predict(scaled, np.array(scorer.weights), scorer.bias)
    return float(roc_auc_score(answers, guess))


def shuffled_ranking(clues, answers, val_clues, val_answers, tries=40) -> list[float]:
    """Train on shuffled answers. The average must be near 0.5, or there is a leak.
    One try can land far from 0.5 by chance, because many clues move together."""
    dice = np.random.default_rng(SEED)
    return [
        ranking(fit_sklearn(clues, dice.permutation(answers)), val_clues, val_answers)
        for _ in range(tries)
    ]


def choose_cutoffs(scorer, answers: list[dict], found) -> scoring.Scorer:
    """The best trade-off between changes caught and false alarms."""
    quick = scored(scorer, found)

    def numbers(look, serious) -> tuple[float, float, float]:
        trial = replace(quick, cutoffs=(look, serious))
        s = scores.summary(
            [scores.outcome(a, found[a["file"]], trial) for a in answers]
        )
        names = ("caught as serious", "false alarms on honest files")
        shares = [s[n][0] / s[n][1] for n in (*names, "needs a look on honest files")]
        return tuple(shares)

    def worth(cutoff) -> float:
        caught, alarms, _ = numbers(cutoff, cutoff)
        return caught - COST_OF_FALSE_ALARM * alarms

    grid = [round(float(x), 2) for x in np.arange(0.02, 1.0, 0.02)]
    serious = max(grid, key=lambda c: (worth(c), c))
    calm = (c for c in grid if c < serious and numbers(c, serious)[2] <= MOST_LOOKS)
    return replace(scorer, cutoffs=(next(calm, serious), serious))


def scored(scorer: scoring.Scorer, found: dict[str, FileRead]) -> scoring.Scorer:
    """The same scorer with every score worked out in advance, because trying many
    cut-offs must not mean scoring everything again."""
    every = [e.clued for read in found.values() for e in read.examples]
    known = dict(zip(map(id, every), scorer.score_many(every), strict=True))
    return _Known(scorer.name, scorer.cutoffs, known)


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
    fit_all(answers, collect(build.FOLDER, answers))


def fit_all(answers: list[dict], every: dict[str, FileRead]) -> None:
    parts, found = {}, {}
    for split in ("train", "validation"):
        parts[split] = [a for a in answers if a["split"] == split]
        found[split] = {a["file"]: every[a["file"]] for a in parts[split]}
    clues, truth = table(found["train"])
    val_clues, val_truth = table(found["validation"])
    print(
        f"Training: {len(truth)} differences, {truth.sum():.0f} of them matter. "
        f"Validation: {len(val_truth)}, {val_truth.sum():.0f} matter."
    )

    by_hand, library = fit_numpy(clues, truth), fit_sklearn(clues, truth)
    gap = max(abs(a - b) for a, b in zip(by_hand.weights, library.weights, strict=True))
    print(f"Largest gap between the NumPy and scikit-learn weights: {gap:.5f}")
    shuffled = shuffled_ranking(clues, truth, val_clues, val_truth)
    chance = sum(shuffled) / len(shuffled)
    print(f"Trained on shuffled answers, average of {len(shuffled)}: {chance:.2f}")

    models = [by_hand, library, fit_trees(clues, truth)]
    val_answers, val_found = parts["validation"], found["validation"]
    results = {}
    candidates = [scoring.HandRules(), *models]
    for model in candidates:
        started = time.perf_counter()
        rank = None
        if not isinstance(model, scoring.HandRules):
            model = choose_cutoffs(model, val_answers, val_found)
            rank = ranking(model, val_clues, val_truth)
        quick = scored(model, val_found)
        outcomes = [scores.outcome(a, val_found[a["file"]], quick) for a in val_answers]
        numbers = scores.summary(outcomes)
        results[model.name] = {"ranking": rank, "cutoffs": model.cutoffs, **numbers}
        print(f"\n{model.name}: cut-offs {model.cutoffs}, ranking {rank}")
        for name, (hits, total) in numbers.items():
            print(f"  {name:<32}{scores.show(hits, total)}")
        print(f"  ({time.perf_counter() - started:.0f} s)")
        if model.name == library.name:
            chosen = model

    print("\nWeights, largest first (clues are on the same scale):")
    order = sorted(zip(CLUES, chosen.weights, strict=True), key=lambda x: -abs(x[1]))
    for name, weight in order:
        print(f"  {weight:+.2f}  {name:<20} {CLUES[name]}")
    about = {
        "test set version": build.VERSION,
        "seed": SEED,
        "strength": STRENGTH,
        "training differences": len(truth),
        "that matter": int(truth.sum()),
        "cost of a false alarm": COST_OF_FALSE_ALARM,
        "most looks on honest files": MOST_LOOKS,
        "gap to the NumPy version": round(gap, 6),
        "shuffled answers, average ranking": round(chance, 3),
    }
    save(chosen, about)
    RESULTS.parent.mkdir(exist_ok=True)
    text = json.dumps({"about": about, "models": results}, indent=1) + "\n"
    RESULTS.write_text(text, encoding="utf-8", newline="\n")
