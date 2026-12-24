"""The sequences of 5G's synchronisation, as TS 38.211 defines them."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

LENGTH = 127  # of the two synchronisation signals
CELLS = 1008  # physical cell identities: 3 x N_ID1 + N_ID2, with 336 values of N_ID1


def _m_sequence(tap: int, first):
    """x(i + 7) = x(i + tap) + x(i), over one period of 127."""
    x = list(first)
    for i in range(LENGTH - 7):
        x.append(x[i + tap] ^ x[i])
    return np.array(x)


# ANCHOR: pss
@lru_cache
def pss(n_id2: int):
    """The primary signal: one m-sequence, started at one of three places."""
    x = _m_sequence(4, (0, 1, 1, 0, 1, 1, 1))
    return 1.0 - 2 * np.roll(x, -43 * n_id2)


# ANCHOR_END: pss


# ANCHOR: sss
@lru_cache
def sss(n_id1: int, n_id2: int):
    """The secondary signal: two m-sequences multiplied, their shifts naming the cell."""
    x0 = _m_sequence(4, (1, 0, 0, 0, 0, 0, 0))
    x1 = _m_sequence(1, (1, 0, 0, 0, 0, 0, 0))
    m0 = 15 * (n_id1 // 112) + 5 * n_id2
    m1 = n_id1 % 112
    return (1.0 - 2 * np.roll(x0, -m0)) * (1.0 - 2 * np.roll(x1, -m1))


# ANCHOR_END: sss


@lru_cache
def all_sss(n_id2: int):
    return np.stack([sss(n_id1, n_id2) for n_id1 in range(336)])


def gold(c_init: int, length: int):
    """The pseudo-random bits that 5G scrambles with: two 31-stage registers added."""
    skip = 1600
    x1 = [1] + [0] * 30
    x2 = [(c_init >> i) & 1 for i in range(31)]
    for n in range(skip + length - 31):
        x1.append(x1[n + 3] ^ x1[n])
        x2.append(x2[n + 3] ^ x2[n + 2] ^ x2[n + 1] ^ x2[n])
    return np.array(x1[skip : skip + length]) ^ np.array(x2[skip : skip + length])


def zadoff_chu(root: int, length: int):
    """Constant amplitude, and shifted copies of itself do not correlate at all."""
    i = np.arange(length)
    return np.exp(-1j * np.pi * root * ((i * (i + 1)) % (2 * length)) / length)
