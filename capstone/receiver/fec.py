"""Error correction for a frame of any length: a low-density parity-check code, shortened.

The code is made just big enough for the bits there are. The places left over are filled with
zeros, which are not sent: the receiver knows them for certain. The bits that are sent are
shuffled, so that a burst of bad symbols is spread over the whole word.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from codes import ldpc

COLUMNS = 24
# For each rate: block rows of checks, and how many checks sit on each information column.
SHAPES = {
    "1/2": (12, (8,) * 3 + (3,) * 9),
    "3/4": (6, (5,) * 4 + (3,) * 14),
}
SMALLEST = 8  # the side of a square below which the checks tangle
CERTAIN = 1e3  # the likelihood of a bit that was never in doubt


@lru_cache
def shape(rate: str, length: int) -> ldpc.Shape:
    """The smallest code of this rate that holds length bits."""
    if rate not in SHAPES:
        raise ValueError(f"code must be one of {', '.join(SHAPES)}")
    rows, degrees = SHAPES[rate]
    return ldpc.Shape(rows, COLUMNS, degrees, max(-(-length // (COLUMNS - rows)), SMALLEST))


def sent_bits(rate: str, length: int) -> int:
    """Bits on the air for length bits of data."""
    code = shape(rate, length)
    return length + code.n - code.k


def _order(count: int):
    return np.random.default_rng(count).permutation(count)


# ANCHOR: shorten
def encode(bits, rate: str):
    """The bits to send: the data and the parity, shuffled."""
    code = shape(rate, len(bits))
    word = ldpc.encode(np.pad(bits, (0, code.k - len(bits))), code)
    sent = np.concatenate([bits, word[code.k :]])
    return sent[_order(len(sent))]


def decode(likelihood, length: int, rate: str):
    """The length data bits, from the likelihoods of the bits that were sent."""
    code = shape(rate, length)
    sent = np.empty(len(likelihood))
    sent[_order(len(likelihood))] = likelihood
    known = np.full(code.k - length, -CERTAIN)  # the zeros that filled the code
    bits, _ = ldpc.decode(np.concatenate([sent[:length], known, sent[length:]]), code=code)
    return bits[:length]


# ANCHOR_END: shorten
