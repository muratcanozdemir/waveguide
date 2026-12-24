"""An LDPC code for each scheme, and more parity for its retransmissions.

The first transmission is a whole codeword of a quasi-cyclic code of the scheme's own rate,
exactly one slot long. A retransmission does not repeat it: it sends new bits, each the
exclusive or of a few bits of the codeword, which give the decoder that many more checks.
NR's codes grow the same way [3GPP TS 38.212].
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from codes import ldpc

COLUMNS = 24
# Block rows of checks for each rate, and how many checks sit on each information column.
SHAPES = {
    "1/2": (12, (8,) * 3 + (3,) * 9),
    "2/3": (8, (7,) * 4 + (3,) * 12),
    "3/4": (6, (5,) * 4 + (3,) * 14),
    "5/6": (4, (3,) * 20),
}
PICK = 3  # bits of the codeword in each extra check
ITERATIONS = 20  # a block that will decode has nearly always done so by then


def shape(rate: str, length: int) -> ldpc.Shape:
    """The code of this rate whose codeword has this many bits."""
    rows, degrees = SHAPES[rate]
    return ldpc.Shape(rows, COLUMNS, degrees, length // COLUMNS)


# ANCHOR: extension
@lru_cache
def extension(code: ldpc.Shape):
    """For each block of extra bits, the codeword bits that each of them is the sum of.

    The blocks are as many as the codeword has, so one retransmission halves the code rate.
    Columns are taken in turn, to give every bit of the codeword the same number of checks.
    """
    rng = np.random.default_rng(2)
    order = np.concatenate([rng.permutation(code.columns) for _ in range(PICK)])
    rows = []
    for columns in order.reshape(-1, PICK):
        shifts = rng.integers(0, code.block, PICK)
        rows.append(
            np.stack(
                [
                    c * code.block + (np.arange(code.block) + s) % code.block
                    for c, s in zip(columns, shifts, strict=True)
                ],
                axis=1,
            )
        )
    return tuple(rows)


def encode(bits, code: ldpc.Shape):
    """The codeword, then the extra bits."""
    word = ldpc.encode(bits, code)
    extra = [word[row].sum(axis=1) % 2 for row in extension(code)]
    return np.concatenate([word, *extra])


# ANCHOR_END: extension


def decode(likelihood, code: ldpc.Shape):
    """The block from the summed likelihoods of the codeword and the extra bits.

    A check whose extra bit was never heard says nothing about the others, so is left out.
    """
    rows = list(ldpc.checks(code))
    for i, row in enumerate(extension(code)):
        positions = code.n + i * code.block + np.arange(code.block)
        if np.any(likelihood[positions]):
            rows.append(np.column_stack([row, positions]))
    bits, _ = ldpc.propagate(likelihood, rows, ITERATIONS)
    return bits[: code.k]
