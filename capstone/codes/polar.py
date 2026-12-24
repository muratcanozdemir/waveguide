"""Polar codes: successive cancellation, and a list of the likeliest words with a CRC.

Likelihoods are log ratios, positive for a 1, as in Stage 14.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

N = 1024
K = 512
CRC = 0x621  # x^11 + x^10 + x^9 + x^5 + 1, the 11-bit check of 5G (TS 38.212)
CRC_BITS = 11
DESIGN_DB = 2.0  # the Eb/N0 for which the bit positions are chosen


def crc(bits):
    """The remainder of the bits, followed by zeros, divided by the polynomial."""
    register = 0
    for bit in np.asarray(bits).tolist():
        top = (register >> (CRC_BITS - 1)) ^ bit
        register = ((register << 1) & ((1 << CRC_BITS) - 1)) ^ (CRC if top else 0)
    return np.array([(register >> i) & 1 for i in range(CRC_BITS - 1, -1, -1)])


def _phi(x):
    return (
        np.exp(-0.4527 * x**0.86 + 0.0218)
        if x < 10
        else np.sqrt(np.pi / x) * np.exp(-x / 4) * (1 - 10 / (7 * x))
    )


def _inverse_phi(y):
    low, high = 1e-9, 1e5
    for _ in range(80):
        middle = (low + high) / 2
        low, high = (middle, high) if _phi(middle) > y else (low, middle)
    return low


def _worse(mean):
    """The mean of the sum of two bits, each known with this one. Never more than it."""
    p = _phi(mean)
    # 2p - p^2 rather than 1 - (1 - p)^2, which would round a tiny p away to nothing.
    return min(_inverse_phi(p * (2 - p)), mean) if p > 0 else mean


# ANCHOR: construct
@lru_cache
def reliability(design_db: float = DESIGN_DB):
    """How good each of the N positions is, as the mean likelihood it would be decoded with.

    One step of the transform turns two equal channels into a worse and a better one. Their
    means follow from the Gaussian approximation; ten steps give all 1024 positions.
    """
    means = [4 * (K / N) * 10 ** (design_db / 10)]  # 2 / noise variance, for BPSK
    for _ in range(int(np.log2(N))):
        means = [m for x in means for m in (_worse(x), 2 * x)]
    return np.array(means)


@lru_cache
def frozen():
    """True where the position is too poor to carry anything, and is always 0."""
    mask = np.ones(N, dtype=bool)
    mask[np.argsort(reliability(), kind="stable")[-(K + CRC_BITS) :]] = False
    return mask


# ANCHOR_END: construct


def transform(u):
    """The polar transform along the last axis: (a, b) becomes (a + b, b), at every scale."""
    x = np.array(u, dtype=int)
    half = 1
    while half < x.shape[-1]:
        for start in range(0, x.shape[-1], 2 * half):
            x[..., start : start + half] ^= x[..., start + half : start + 2 * half]
        half *= 2
    return x


def encode(bits):
    """K information bits and their CRC in the good positions, through the transform."""
    u = np.zeros(N, int)
    u[~frozen()] = np.concatenate([bits, crc(bits)])
    return transform(u)


# ANCHOR: decode
def decode(likelihood, size: int = 8):
    """Successive cancellation, keeping the size likeliest words so far.

    size 1 is plain successive cancellation. Of the survivors, the likeliest that passes the
    CRC is the answer.
    """
    candidates, penalty = survivors(likelihood, frozen(), size)
    for i in np.argsort(penalty, kind="stable"):
        if np.array_equal(crc(candidates[i, :K]), candidates[i, K:]):
            return candidates[i, :K]
    return candidates[np.argmin(penalty), :K]


def survivors(likelihood, mask, size: int):
    """The list itself, for any code of this kind: mask is True where a position is frozen.

    Returns each surviving word's unfrozen bits, and how unlikely each is.
    """
    penalty = np.zeros(1)  # how unlikely each word in the list is

    def node(alpha, start):
        """Decode the stretch of bits that alpha, paths x length, is about.

        Returns the stretch re-encoded for each surviving path, and which incoming path
        each survivor grew from.
        """
        nonlocal penalty
        paths, length = alpha.shape
        if mask[start : start + length].all():
            penalty = penalty + np.maximum(-alpha, 0).sum(axis=1)
            return np.zeros((paths, length), int), np.arange(paths)
        if length == 1:
            # Try both values; going against the likelihood costs its size.
            both = np.concatenate(
                [penalty + np.maximum(-alpha[:, 0], 0), penalty + np.maximum(alpha[:, 0], 0)]
            )
            keep = np.argsort(both, kind="stable")[:size]
            penalty = both[keep]
            return (keep // paths)[:, None], keep % paths
        half = length // 2
        a, b = alpha[:, :half], alpha[:, half:]
        # First half: what the sum of the two bits looks like.
        left, first = node(np.sign(a) * np.sign(b) * np.minimum(np.abs(a), np.abs(b)), start)
        a, b, left_kept = a[first], b[first], left
        # Second half: with the first now decided, both likelihoods speak about it.
        right, second = node(b + (1 - 2 * left_kept) * a, start + half)
        return np.concatenate([left_kept[second] ^ right, right], axis=1), first[second]

    # Inside, positive means 0.
    words, _ = node(-np.asarray(likelihood, dtype=float)[None, :], 0)
    # The transform undoes itself.
    return transform(words)[:, ~mask], penalty


# ANCHOR_END: decode
