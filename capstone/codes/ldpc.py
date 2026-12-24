"""A quasi-cyclic low-density parity-check code of rate 1/2, and its decoder.

The parity-check matrix is a grid of BLOCK x BLOCK squares, each empty or an identity matrix
shifted round by some amount. Its shape follows the codes of Wi-Fi and 5G; the shifts are
chosen here, not copied from either standard. A Shape gives other lengths and rates.

Likelihoods are log ratios, positive for a 1, as in Stage 14.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

BLOCK = 64
ROWS = 8  # block rows of checks
COLUMNS = 16  # block columns of code bits, the first ROWS of them the information
K = ROWS * BLOCK
N = COLUMNS * BLOCK
DEGREES = (7, 7, 3, 3, 3, 3, 3, 3)  # checks on each information column: a few bits get many
SCALE = 0.8  # min-sum overstates what a check knows: shrink it


@dataclass(frozen=True)
class Shape:
    """A code's size: one block row of checks for each of rows, and degrees for the rest."""

    rows: int = ROWS
    columns: int = COLUMNS
    degrees: tuple = DEGREES  # checks on each of the columns - rows information columns
    block: int = BLOCK  # the side of a square: the code's length follows from it

    @property
    def k(self) -> int:
        return (self.columns - self.rows) * self.block

    @property
    def n(self) -> int:
        return self.columns * self.block


HALF = Shape()  # the code of the codes capstone: rate 1/2, 1024 bits


def _closes_square(shifts, row: int, column: int, shift: int, block: int) -> bool:
    """Would this shift join two bits to the same two checks?"""
    rows, columns = shifts.shape
    for other in range(columns):
        if other == column or shifts[row, other] < 0:
            continue
        for below in range(rows):
            if below == row or shifts[below, column] < 0 or shifts[below, other] < 0:
                continue
            if (shift - shifts[row, other] + shifts[below, other] - shifts[below, column]) % block == 0:
                return True
    return False


# ANCHOR: matrix
@lru_cache
def shifts(code: Shape = HALF):
    """The shift of each square of the parity-check matrix, -1 where it is empty."""
    rng = np.random.default_rng(1)
    table = np.full((code.rows, code.columns), -1)
    first = code.columns - code.rows  # the first parity column
    # The parity columns: one with three squares, then a staircase, which encodes by itself.
    table[0, first] = table[code.rows - 1, first] = 1
    table[code.rows // 2, first] = 0
    for i in range(1, code.rows):
        table[i - 1, first + i] = table[i, first + i] = 0
    # The information columns: spread the squares evenly over the rows, and choose shifts
    # that close no cycle of four, round which a decoder would only hear itself.
    for column, degree in enumerate(code.degrees):
        rows = sorted(range(code.rows), key=lambda r: ((table[r] >= 0).sum(), rng.random()))[:degree]
        for row in rows:
            order = rng.permutation(code.block)
            choices = [s for s in order if not _closes_square(table, row, column, s, code.block)]
            # Small squares can leave no choice: then one cycle of four is let in.
            table[row, column] = choices[0] if choices else order[0]
    return table


# ANCHOR_END: matrix


@lru_cache
def checks(code: Shape = HALF):
    """For each block row, the code bits in each of its BLOCK checks."""
    rows = []
    for line in shifts(code):
        used = np.flatnonzero(line >= 0)
        rows.append(
            np.stack([c * code.block + (np.arange(code.block) + line[c]) % code.block for c in used], axis=1)
        )
    return tuple(rows)


def failing(bits, code: Shape = HALF) -> int:
    """How many parity checks a word does not satisfy. A codeword satisfies them all."""
    return int(sum((bits[row].sum(axis=1) % 2).sum() for row in checks(code)))


# ANCHOR: encode
def encode(bits, code: Shape = HALF):
    """The information bits followed by the parity bits."""
    table = shifts(code)
    first = code.columns - code.rows
    information = np.asarray(bits, dtype=int).reshape(first, code.block)
    # What the information adds to each block row of checks.
    sums = np.zeros((code.rows, code.block), int)
    for row, column in zip(*np.nonzero(table[:, :first] >= 0), strict=True):
        sums[row] ^= np.roll(information[column], -table[row, column])
    # Adding all the rows cancels everything but the first parity block.
    parity = np.zeros((code.rows, code.block), int)
    parity[0] = np.bitwise_xor.reduce(sums, axis=0)
    # Then each row of the staircase gives the next block.
    parity[1] = sums[0] ^ np.roll(parity[0], -table[0, first])
    for i in range(1, code.rows - 1):
        parity[i + 1] = sums[i] ^ parity[i]
        if i == code.rows // 2:
            parity[i + 1] ^= parity[0]
    return np.concatenate([information.ravel(), parity.ravel()])


# ANCHOR_END: encode


# ANCHOR: decode
def propagate(likelihood, rows, iterations: int = 30):
    """Belief propagation: every check tells each of its bits what the others imply.

    rows is a list of arrays, each a row of the bit positions in some checks that share no
    bit. Returns a decision on every bit, and how many checks failed after each iteration.
    It stops as soon as none do.
    """
    # Inside, positive means 0, so that a parity check multiplies signs.
    total = -np.asarray(likelihood, dtype=float)
    messages = [np.zeros(row.shape) for row in rows]
    history = []
    for _ in range(iterations):
        for row, message in zip(rows, messages, strict=True):
            heard = total[row] - message  # what each bit says, without this check's own opinion
            size = np.abs(heard)
            order = np.argsort(size, axis=1)
            smallest, second = np.take_along_axis(size, order[:, :2], axis=1).T
            # Each bit gets the weakest of the others: the second smallest for the weakest itself.
            weakest = np.repeat(smallest[:, None], row.shape[1], axis=1)
            np.put_along_axis(weakest, order[:, :1], second[:, None], axis=1)
            sign = np.where(heard < 0, -1.0, 1.0)
            message[:] = SCALE * sign * sign.prod(axis=1, keepdims=True) * weakest
            total[row] = heard + message
        history.append(int(sum(((total[row] < 0).sum(axis=1) % 2).sum() for row in rows)))
        if not history[-1]:
            break
    return (total < 0).astype(int), history


def decode(likelihood, iterations: int = 30, code: Shape = HALF):
    """The information bits, and how many checks failed after each iteration."""
    bits, history = propagate(likelihood, checks(code), iterations)
    return bits[: code.k], history


# ANCHOR_END: decode
