"""The master information block, and its way through the broadcast channel's code.

The fields are those of TS 38.331 and the CRC that of TS 38.212. The polar code's positions
are chosen as in the codes capstone rather than from 5G's table, and there is no
interleaving, so a real phone would not read these bits.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from codes import polar

from cellsearch.sequences import gold

N = 512
CODED = 864  # bits that the block's 432 QPSK symbols carry
PAYLOAD = 32
CRC24C = 0xB2B117
FIELDS = (  # name, bits: the 24 of the message, then 8 added by the physical layer
    ("choice", 1),
    ("frame_high", 6),
    ("spacing", 1),
    ("subcarrier_offset", 4),
    ("dmrs_position", 1),
    ("sib1", 8),
    ("barred", 1),
    ("reselection", 1),
    ("spare", 1),
    ("frame_low", 4),
    ("half_frame", 1),
    ("reserved", 3),
)


@dataclass(frozen=True)
class Mib:
    """What a cell tells everybody: above all, the number of the frame now being sent."""

    frame: int = 0  # 0 to 1023
    subcarrier_offset: int = 0
    sib1: int = 0  # where to look for the rest of the cell's information
    barred: bool = False


def to_bits(mib: Mib):
    values = dict.fromkeys((name for name, _ in FIELDS), 0)
    values.update(
        frame_high=mib.frame >> 4,
        frame_low=mib.frame & 15,
        subcarrier_offset=mib.subcarrier_offset,
        sib1=mib.sib1,
        barred=int(mib.barred),
    )
    return np.array([(values[name] >> i) & 1 for name, width in FIELDS for i in range(width - 1, -1, -1)])


def from_bits(bits) -> Mib:
    values, at = {}, 0
    for name, width in FIELDS:
        values[name] = int("".join(str(int(b)) for b in bits[at : at + width]), 2)
        at += width
    return Mib(
        16 * values["frame_high"] + values["frame_low"],
        values["subcarrier_offset"],
        values["sib1"],
        bool(values["barred"]),
    )


def crc24(bits):
    register = 0
    for bit in np.asarray(bits).tolist():
        top = (register >> 23) ^ bit
        register = ((register << 1) & 0xFFFFFF) ^ (CRC24C if top else 0)
    return np.array([(register >> i) & 1 for i in range(23, -1, -1)])


@lru_cache
def frozen():
    means = [4 * (PAYLOAD + 24) / N]
    for _ in range(9):
        means = [m for x in means for m in (polar._worse(x), 2 * x)]
    mask = np.ones(N, bool)
    mask[np.argsort(means, kind="stable")[-(PAYLOAD + 24) :]] = False
    return mask


@lru_cache
def scrambling(cell: int):
    return gold(cell, CODED)


# ANCHOR: code
def encode(mib: Mib, cell: int):
    """32 bits and a 24-bit CRC, polar coded into 512, repeated to 864 and scrambled."""
    u = np.zeros(N, int)
    bits = to_bits(mib)
    u[~frozen()] = np.concatenate([bits, crc24(bits)])
    coded = np.resize(polar.transform(u), CODED)
    return coded ^ scrambling(cell)


def decode(likelihood, cell: int, size: int = 8) -> Mib | None:
    """Undo the scrambling, add up the repeats and decode. None if no word passes the CRC."""
    likelihood = likelihood * (1 - 2 * scrambling(cell))
    combined = likelihood[:N].copy()
    combined[: CODED - N] += likelihood[N:]
    words, penalty = polar.survivors(combined, frozen(), size)
    for i in np.argsort(penalty, kind="stable"):
        if np.array_equal(crc24(words[i, :PAYLOAD]), words[i, PAYLOAD:]):
            return from_bits(words[i, :PAYLOAD])
    return None


# ANCHOR_END: code
