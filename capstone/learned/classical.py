"""Receivers designed from a model of the link, their few numbers fitted to training symbols."""

from __future__ import annotations

import numpy as np

from learned.link import POINTS, bits_of, windows

REACH = 5


def nearest_bits(estimates):
    return bits_of(np.argmin(np.abs(estimates[:, None] - POINTS[None, :]), axis=1))


# ANCHOR: features
def linear_features(y):
    """A linear equaliser's inputs: the samples around each symbol."""
    return windows(y, REACH)


def polynomial_features(y):
    """Those, and products of three of the nearest samples, x x x*.

    A squashing amplifier followed by echoes makes exactly such products (the first terms of a
    Volterra series), so a weighted sum of them can undo it.
    """
    near = windows(y, 2)
    size = near.shape[1]
    products = [
        near[:, i] * near[:, j] * near[:, k].conj()
        for i in range(size)
        for j in range(i, size)
        for k in range(size)
    ]
    return np.column_stack([windows(y, REACH), *products])


# ANCHOR_END: features


# ANCHOR: fit
def fit(features, y, labels, ridge: float = 1e-3):
    """The weights that bring training symbols closest to where they were sent from."""
    a = features(y)
    gram = a.conj().T @ a + ridge * np.eye(a.shape[1])
    return np.linalg.solve(gram, a.conj().T @ POINTS[labels])


# ANCHOR_END: fit


def decide(features, weights, y):
    return nearest_bits(features(y) @ weights)
