"""A quasi-cyclic low-density parity-check code of rate 1/2, and its decoder.

The parity-check matrix is a grid of BLOCK x BLOCK squares, each empty or an identity matrix
shifted round by some amount. Its shape follows the codes of Wi-Fi and 5G; the shifts are
chosen here, not copied from either standard.

Likelihoods are log ratios, positive for a 1, as in Stage 10.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

BLOCK = 64
ROWS = 8  # block rows of checks
COLUMNS = 16  # block columns of code bits, the first ROWS of them the information
K = ROWS * BLOCK
N = COLUMNS * BLOCK
DEGREES = (7, 7, 3, 3, 3, 3, 3, 3)  # checks on each information column: a few bits get many
MIDDLE = ROWS // 2
SCALE = 0.8  # min-sum overstates what a check knows: shrink it


def _closes_square(shifts, row: int, column: int, shift: int) -> bool:
    """Would this shift join two bits to the same two checks?"""
    for other in range(COLUMNS):
        if other == column or shifts[row, other] < 0:
            continue
        for below in range(ROWS):
            if below == row or shifts[below, column] < 0 or shifts[below, other] < 0:
                continue
            if (shift - shifts[row, other] + shifts[below, other] - shifts[below, column]) % BLOCK == 0:
                return True
    return False


# ANCHOR: matrix
@lru_cache
def shifts():
    """The shift of each square of the parity-check matrix, -1 where it is empty."""
    rng = np.random.default_rng(1)
    table = np.full((ROWS, COLUMNS), -1)
    # The parity columns: one with three squares, then a staircase, which encodes by itself.
    table[0, ROWS] = table[ROWS - 1, ROWS] = 1
    table[MIDDLE, ROWS] = 0
    for i in range(1, ROWS):
        table[i - 1, ROWS + i] = table[i, ROWS + i] = 0
    # The information columns: spread the squares evenly over the rows, and choose shifts
    # that close no cycle of four, round which a decoder would only hear itself.
    for column, degree in enumerate(DEGREES):
        rows = sorted(range(ROWS), key=lambda r: ((table[r] >= 0).sum(), rng.random()))[:degree]
        for row in rows:
            choices = [s for s in rng.permutation(BLOCK) if not _closes_square(table, row, column, s)]
            table[row, column] = choices[0]
    return table


# ANCHOR_END: matrix


@lru_cache
def checks():
    """For each block row, the code bits in each of its BLOCK checks."""
    rows = []
    for line in shifts():
        used = np.flatnonzero(line >= 0)
        rows.append(np.stack([c * BLOCK + (np.arange(BLOCK) + line[c]) % BLOCK for c in used], axis=1))
    return tuple(rows)


def failing(bits) -> int:
    """How many parity checks a word does not satisfy. A codeword satisfies them all."""
    return int(sum((bits[row].sum(axis=1) % 2).sum() for row in checks()))


# ANCHOR: encode
def encode(bits):
    """The K information bits followed by K parity bits."""
    table = shifts()
    information = np.asarray(bits, dtype=int).reshape(ROWS, BLOCK)
    # What the information adds to each block row of checks.
    sums = np.zeros((ROWS, BLOCK), int)
    for row, column in zip(*np.nonzero(table[:, :ROWS] >= 0), strict=True):
        sums[row] ^= np.roll(information[column], -table[row, column])
    # Adding all the rows cancels everything but the first parity block.
    parity = np.zeros((ROWS, BLOCK), int)
    parity[0] = np.bitwise_xor.reduce(sums, axis=0)
    # Then each row of the staircase gives the next block.
    parity[1] = sums[0] ^ np.roll(parity[0], -table[0, ROWS])
    for i in range(1, ROWS - 1):
        parity[i + 1] = sums[i] ^ parity[i]
        if i == MIDDLE:
            parity[i + 1] ^= parity[0]
    return np.concatenate([information.ravel(), parity.ravel()])


# ANCHOR_END: encode


# ANCHOR: decode
def decode(likelihood, iterations: int = 30):
    """Belief propagation: every check tells each of its bits what the others imply.

    Returns the information bits, and how many checks failed after each iteration. It stops
    as soon as none do.
    """
    # Inside, positive means 0, so that a parity check multiplies signs.
    total = -np.asarray(likelihood, dtype=float)
    rows = checks()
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
        history.append(failing((total < 0).astype(int)))
        if not history[-1]:
            break
    return (total[:K] < 0).astype(int), history


# ANCHOR_END: decode
