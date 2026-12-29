"""Exercise: write logistic regression yourself.

Fill in the four functions marked TODO. Then check your work:

    uv run python -m pytest study -q

Look at src/shield_pdf/lab/logreg.py only after you have tried. Do them in order,
because each one uses the one before. Useful: np.exp, np.log, np.mean, np.sum and
the @ sign, which multiplies a table by a list of weights.
"""

import numpy as np


def sigmoid(total):
    """Squash any number into 0 to 1. This part is given."""
    return 1 / (1 + np.exp(-np.clip(total, -500, 500)))


def predict(clues, weights, bias):
    """1. Prediction. Multiply each clue by its weight, add everything and the bias,
    then squash the total."""
    raise NotImplementedError("TODO 1")


def loss(scores, answers, weights, strength):
    """2. Loss. For an answer of 1 the cost is -log(score). For an answer of 0 it is
    -log(1 - score). Take the average, then add strength / 2 * (sum of the squared
    weights). Add 1e-12 inside each log, so that it never sees a zero."""
    raise NotImplementedError("TODO 2")


def gradient(clues, scores, answers, weights, strength):
    """3. Gradient. The error is scores - answers. For each weight: the average of
    error times that clue, plus strength times the weight. For the bias: the average
    error. Return both."""
    raise NotImplementedError("TODO 3")


def train(clues, answers, strength=0.001, step=1.0, rounds=20000):
    """4. Training loop. Start with zeros. In each round: predict, get the gradient,
    and move the weights and the bias a small step the other way. Return both."""
    raise NotImplementedError("TODO 4")
