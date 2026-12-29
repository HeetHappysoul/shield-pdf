"""Tells you which of the four parts are right. Run: uv run python -m pytest study -q"""

import logreg_exercise as mine
import numpy as np
import pytest

from shield_pdf.lab import logreg

DICE = np.random.default_rng(1)
CLUES = DICE.normal(size=(200, 3))
ANSWERS = (CLUES @ np.array([1.5, -2.0, 0.3]) + DICE.normal(size=200) > 0).astype(float)
WEIGHTS, BIAS, STRENGTH = np.array([0.5, -0.4, 0.1]), 0.2, 0.01


def _run(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except NotImplementedError as todo:
        pytest.skip(f"not written yet: {todo}")


def test_1_prediction():
    got = _run(mine.predict, CLUES, WEIGHTS, BIAS)
    assert np.allclose(got, logreg.predict(CLUES, WEIGHTS, BIAS))


def test_2_loss():
    scores = logreg.predict(CLUES, WEIGHTS, BIAS)
    got = _run(mine.loss, scores, ANSWERS, WEIGHTS, STRENGTH)
    assert np.isclose(got, logreg.loss(scores, ANSWERS, WEIGHTS, STRENGTH))


def test_3_gradient():
    scores = logreg.predict(CLUES, WEIGHTS, BIAS)
    weights, bias = _run(mine.gradient, CLUES, scores, ANSWERS, WEIGHTS, STRENGTH)
    right = logreg.gradient(CLUES, scores, ANSWERS, WEIGHTS, STRENGTH)
    assert np.allclose(weights, right[0])
    assert np.isclose(bias, right[1])


def test_4_training():
    weights, bias = _run(mine.train, CLUES, ANSWERS, STRENGTH)
    right = logreg.train(CLUES, ANSWERS, STRENGTH)
    assert np.allclose(weights, right[0], atol=1e-3)
    assert np.isclose(bias, right[1], atol=1e-3)
