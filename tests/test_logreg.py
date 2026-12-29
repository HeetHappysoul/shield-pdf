import numpy as np
from sklearn.linear_model import LogisticRegression

from shield_pdf.lab import logreg


def example(rows=400, seed=0):
    dice = np.random.default_rng(seed)
    clues = dice.normal(size=(rows, 4))
    truth = logreg.sigmoid(clues @ np.array([2.0, -1.0, 0.0, 0.5]) - 0.7)
    return clues, (dice.random(rows) < truth).astype(float)


def test_the_gradient_is_the_slope_of_the_loss():
    clues, answers = example(50)
    weights, bias, tiny = np.array([0.3, -0.2, 0.1, 0.0]), 0.4, 1e-6

    def at(w, b):
        return logreg.loss(logreg.predict(clues, w, b), answers, w, 0.01)

    scores = logreg.predict(clues, weights, bias)
    for_weights, for_bias = logreg.gradient(clues, scores, answers, weights, 0.01)
    for n in range(4):
        step = np.eye(4)[n] * tiny
        slope = (at(weights + step, bias) - at(weights - step, bias)) / (2 * tiny)
        assert abs(slope - for_weights[n]) < 1e-6
    slope = (at(weights, bias + tiny) - at(weights, bias - tiny)) / (2 * tiny)
    assert abs(slope - for_bias) < 1e-6


def test_the_loss_goes_down():
    clues, answers = example()
    _, _, history = logreg.train(clues, answers, rounds=200)
    assert all(b <= a for a, b in zip(history, history[1:], strict=False))


def test_numpy_and_scikit_learn_nearly_match():
    clues, answers = example()
    strength = 0.001
    weights, bias, _ = logreg.train(clues, answers, strength)
    other = LogisticRegression(alpha=strength * len(answers), tol=1e-8, max_iter=5000)
    other.fit(clues, answers)
    assert np.allclose(weights, other.coef_[0], atol=1e-3)
    assert abs(bias - other.intercept_[0]) < 1e-3
