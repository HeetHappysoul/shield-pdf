"""Logistic regression from scratch, in NumPy.

The question for the model: "Does this difference matter?" It answers with a score
from 0 (an honest OCR mistake) to 1 (a change that matters).

    clues      a table. One row per difference, one column per clue
    answers    1 if that difference matters, 0 if it doesn't
    weights    one number per clue. This is what the model learns
    bias       one extra number, the starting point before any clue is counted
"""

import numpy as np

# ---------------------------------------------------------------- 1. Prediction


def sigmoid(total):
    """Squash any number into the range 0 to 1.

    total = 0    gives 0.5   (no idea)
    total = 4    gives 0.98  (almost surely matters)
    total = -4   gives 0.02  (almost surely harmless)
    """
    return 1 / (1 + np.exp(-np.clip(total, -500, 500)))


def predict(clues, weights, bias):
    """Multiply each clue by its weight, add everything up, and squash the total."""
    return sigmoid(clues @ weights + bias)


# ---------------------------------------------------------------- 2. Loss


def loss(scores, answers, weights, strength):
    """How wrong the model is. Lower is better.

    If the answer is 1, only the first part counts, and it is large when the score is
    near 0. If the answer is 0, only the second part counts. So being sure and wrong
    costs a lot, and being unsure costs a little.

    The last part is a small penalty for large weights. It stops the model from
    leaning on one clue too much. This is called L2 regularisation.
    """
    tiny = 1e-12  # so that we never take the logarithm of 0
    wrong = answers * np.log(scores + tiny) + (1 - answers) * np.log(1 - scores + tiny)
    return -np.mean(wrong) + strength / 2 * np.sum(weights**2)


# ---------------------------------------------------------------- 3. Gradient


def gradient(clues, scores, answers, weights, strength):
    """Which way to move each weight to make the loss grow fastest.

    `scores - answers` is how far off each guess is. A clue that is large whenever the
    guess is too high gets a positive gradient, so its weight should go down.
    """
    error = scores - answers
    for_weights = clues.T @ error / len(answers) + strength * weights
    for_bias = np.mean(error)
    return for_weights, for_bias


# ---------------------------------------------------------------- 4. Training loop


def train(clues, answers, strength=0.001, step=1.0, rounds=20000, enough=1e-7):
    """Start from zero, and take many small steps that each lower the loss.

    `step` is how far to move each time. The loop stops early when the gradient is
    almost zero, because then no small move makes the loss lower.
    """
    weights = np.zeros(clues.shape[1])
    bias = 0.0
    history = []
    for _ in range(rounds):
        scores = predict(clues, weights, bias)
        for_weights, for_bias = gradient(clues, scores, answers, weights, strength)
        weights = weights - step * for_weights  # minus: go downhill, not uphill
        bias = bias - step * for_bias
        history.append(loss(scores, answers, weights, strength))
        if max(np.abs(for_weights).max(), abs(for_bias)) < enough:
            break
    return weights, bias, history


# ---------------------------------------------------------------- Before training


def standardise(clues):
    """Put all clues on the same scale: average 0, spread 1.

    Without this, a clue counted in tens would drown out a clue counted in tenths.
    The averages and spreads are saved, because new files need the same treatment.
    """
    middle = clues.mean(axis=0)
    spread = clues.std(axis=0)
    spread[spread == 0] = 1.0  # a clue that never changes teaches nothing
    return (clues - middle) / spread, middle, spread
