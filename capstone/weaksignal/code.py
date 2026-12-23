"""A (174, 91) low-density parity-check code: its matrix, encoder and decoder.

Likelihoods are log ratios, positive for a 1, as in Stage 10.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

N = 174
K = 91
CHECKS = N - K
WEIGHT = 3  # checks on each bit


@lru_cache
def matrix():
    """The parity-check matrix, checks x bits, the bits put in an order that encodes easily.

    Each bit joins the three least-used checks that leave no two bits sharing two checks.
    Returns the matrix and the rows that give the parity bits from the information bits.
    """
    seed = 0
    while True:
        rng = np.random.default_rng(seed)
        seed += 1
        h = np.zeros((CHECKS, N), np.uint8)
        together = np.zeros((CHECKS, CHECKS), bool)  # two checks that already share a bit
        for bit in range(N):
            chosen = []
            for row in sorted(range(CHECKS), key=lambda r: (h[r].sum(), rng.random())):
                if not any(together[row, other] for other in chosen):
                    chosen.append(row)
                    if len(chosen) == WEIGHT:
                        break
            h[chosen, bit] = 1
            for a in chosen:
                together[a, chosen] = True
        solved = _systematic(h)
        if solved is not None:
            return solved


def _systematic(h):
    """Row-reduce h so that the last CHECKS columns, after reordering, are the identity."""
    m = h.copy()
    pivots = []
    row = 0
    for column in range(N - 1, -1, -1):
        found = np.flatnonzero(m[row:, column])
        if not len(found):
            continue
        m[[row, row + found[0]]] = m[[row + found[0], row]]
        others = np.flatnonzero(m[:, column])
        m[others[others != row]] ^= m[row]
        pivots.append(column)
        row += 1
        if row == CHECKS:
            break
    if row < CHECKS:
        return None  # the checks were not independent
    free = [c for c in range(N) if c not in set(pivots)]
    order = free + pivots  # information first, then the bit each reduced row solves for
    return h[:, order], m[:, free]


def encode(bits):
    """The K information bits followed by the parity bits."""
    _, parity = matrix()
    bits = np.asarray(bits, dtype=np.uint8)
    return np.concatenate([bits, parity @ bits % 2]).astype(int)


@lru_cache
def neighbours():
    """The bits of each check, padded to the longest, and which entries are real."""
    h, _ = matrix()
    width = int(h.sum(axis=1).max())
    bits = np.zeros((CHECKS, width), int)
    real = np.zeros((CHECKS, width), bool)
    for i, line in enumerate(h):
        used = np.flatnonzero(line)
        bits[i, : len(used)] = used
        real[i, : len(used)] = True
    return bits, real


# ANCHOR: decode
def decode(likelihood, iterations: int = 40):
    """Belief propagation, sum-product. Returns the whole word, or None if it never checks."""
    # Inside, positive means 0.
    channel = -np.asarray(likelihood, dtype=float)
    bits, real = neighbours()
    message = np.zeros(bits.shape)
    total = channel.copy()
    for _ in range(iterations):
        word = (total < 0).astype(int)
        if not np.any((word[bits] * real).sum(axis=1) % 2):
            return word
        # What each bit says to each check, leaving out what that check said to it.
        half = np.tanh(np.clip(total[bits] - message, -30, 30) / 2)
        half = np.where(real, np.where(np.abs(half) < 1e-12, 1e-12, half), 1.0)
        others = np.clip(half.prod(axis=1, keepdims=True) / half, -0.999999999999, 0.999999999999)
        message = np.where(real, 2 * np.arctanh(others), 0.0)
        total = channel + np.bincount(bits.ravel(), message.ravel(), minlength=N)
    return None


# ANCHOR_END: decode
