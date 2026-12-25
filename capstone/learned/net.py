"""A small neural network that reads bits straight from samples, written out in NumPy."""

from __future__ import annotations

import numpy as np

from learned.link import bits_of, windows

REACH = 5


def inputs(y):
    near = windows(y, REACH)
    return np.hstack([near.real, near.imag]).astype(np.float32)


# ANCHOR: forward
def forward(weights, x):
    """Two layers of tanh units, then one number a bit: its log-odds of being a 1."""
    (w1, b1, w2, b2, w3, b3) = weights
    h1 = np.tanh(x @ w1 + b1)
    h2 = np.tanh(h1 @ w2 + b2)
    return h1, h2, h2 @ w3 + b3


# ANCHOR_END: forward


# ANCHOR: backward
def gradients(weights, x, bits):
    """How the average cross-entropy changes with each weight: the chain rule, backwards."""
    (_, _, w2, _, w3, _) = weights
    h1, h2, odds = forward(weights, x)
    wrong = (1 / (1 + np.exp(-np.clip(odds, -30, 30))) - bits) / len(x)
    d2 = (wrong @ w3.T) * (1 - h2**2)
    d1 = (d2 @ w2.T) * (1 - h1**2)
    return [x.T @ d1, d1.sum(0), h1.T @ d2, d2.sum(0), h2.T @ wrong, wrong.sum(0)]


# ANCHOR_END: backward


# ANCHOR: train
def train(y, labels, width: int = 48, steps: int = 3000, batch: int = 128, rate: float = 0.01, seed: int = 0):
    """Weights fitted to the training symbols by Adam, the step shrinking as it goes."""
    rng = np.random.default_rng(seed)
    x, bits = inputs(y), bits_of(labels).astype(np.float32)
    scale = 1 / np.sqrt(np.mean(np.abs(y) ** 2))
    x = x * scale
    sizes = [(x.shape[1], width), (width, width), (width, bits.shape[1])]
    weights = []
    for before, after in sizes:
        weights += [rng.normal(0, 1 / np.sqrt(before), (before, after)).astype(np.float32)]
        weights += [np.zeros(after, np.float32)]
    mean = [np.zeros_like(w) for w in weights]
    square = [np.zeros_like(w) for w in weights]
    for step in range(1, steps + 1):
        chosen = rng.integers(0, len(x), min(batch, len(x)))
        now = rate * 0.5 * (1 + np.cos(np.pi * step / steps))
        for w, g, m, s in zip(
            weights, gradients(weights, x[chosen], bits[chosen]), mean, square, strict=True
        ):
            m += 0.1 * (g - m)
            s += 0.001 * (g**2 - s)
            w -= now * (m / (1 - 0.9**step)) / (np.sqrt(s / (1 - 0.999**step)) + 1e-8)
    return weights, scale


# ANCHOR_END: train


def decide(model, y):
    weights, scale = model
    return (forward(weights, inputs(y) * scale)[2] > 0).astype(int)
