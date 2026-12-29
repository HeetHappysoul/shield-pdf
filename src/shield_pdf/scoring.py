"""Tool 3: the trained model. It gets the clues about one difference and returns a
score from 0 to 1. Close to 1 means "this difference matters".

The model is a plain JSON file, so loading it can't run any code.
"""

import json
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from shield_pdf.clues import CLUES, Clued

MODEL_FILE = Path(__file__).with_name("model.json")


@dataclass(frozen=True)
class Scorer:
    name: str
    cutoffs: tuple[float, float]  # (needs a look, serious)

    def score(self, clued: Clued) -> float:
        raise NotImplementedError


@dataclass(frozen=True)
class SizeRule(Scorer):
    """The simple rule that the model has to beat: a big enough change matters."""

    name: str = "simple rule"
    cutoffs: tuple[float, float] = (0.5, 0.5)
    characters: int = 2

    def score(self, clued: Clued) -> float:
        edits = round(math.expm1(clued.value("characters_changed")))
        return 1.0 if edits >= self.characters else 0.0


@dataclass(frozen=True)
class Logistic(Scorer):
    weights: tuple[float, ...] = ()
    bias: float = 0.0
    middle: tuple[float, ...] = ()
    spread: tuple[float, ...] = ()

    def score(self, clued: Clued) -> float:
        total = self.bias
        for value, weight, middle, spread in zip(
            clued.values, self.weights, self.middle, self.spread, strict=True
        ):
            total += weight * (value - middle) / spread
        return 1 / (1 + math.exp(-max(-60.0, min(60.0, total))))


@cache
def load(path: Path = MODEL_FILE) -> Scorer:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["clues"] != list(CLUES):
        raise ValueError("model.json was trained with other clues. Train it again.")
    return Logistic(
        name=data["name"],
        cutoffs=tuple(data["cutoffs"]),
        weights=tuple(data["weights"]),
        bias=data["bias"],
        middle=tuple(data["middle"]),
        spread=tuple(data["spread"]),
    )


def default() -> Scorer:
    return load() if MODEL_FILE.exists() else SizeRule()
