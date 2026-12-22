"""One convolutional code made into many rates, and into retransmissions that add to each other.

The rate 1/2 coded bits sit in a ring. Those that a puncturing pattern keeps come first, so
the first transmission of a block is the punctured code; the next one carries on round the
ring, sending what was left out and then repeating [LTE calls this a circular buffer].
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from stage10_digital_comms.signals import conv_encode, viterbi_decode

# Which coded bits to keep, repeating; the two bits of each information bit are side by side.
PATTERNS = {
    "1/2": (1, 1),
    "2/3": (1, 1, 1, 0),
    "3/4": (1, 1, 1, 0, 0, 1),
    "5/6": (1, 1, 1, 0, 0, 1, 1, 0, 0, 1),
}


# ANCHOR: ring
@lru_cache
def ring(rate: str, length: int):
    """The positions of a code of this length in sending order: those the pattern keeps first."""
    keep = np.resize(np.array(PATTERNS[rate], dtype=bool), length)
    return np.concatenate([np.flatnonzero(keep), np.flatnonzero(~keep)])


def select(rate: str, length: int, start: int, count: int):
    """Positions of the coded bits that a transmission of count bits carries from start."""
    return ring(rate, length)[(start + np.arange(count)) % length]


# ANCHOR_END: ring


def encode(bits):
    """Rate 1/2, with the two bits that end the code: 2 (len(bits) + 2) coded bits."""
    return conv_encode(bits)


def decode(likelihood):
    """The block from the summed likelihoods of all coded positions (0 where never sent)."""
    return viterbi_decode(likelihood)


@lru_cache
def interleaver(length: int):
    """A fixed shuffle, so that QAM's weaker bits and any burst are spread over the code."""
    return np.random.default_rng(length).permutation(length)
