"""The synchronisation signal block: what every 5G cell sends, again and again.

Four OFDM symbols of 240 subcarriers: the primary signal, then the broadcast channel, then
the secondary signal with more of the channel above and below it, then the channel again.
Here with 15 kHz between subcarriers and a 256-point FFT.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from cellsearch import message
from cellsearch.sequences import gold, pss, sss

SPACING = 15e3
SIZE = 256
RATE = SPACING * SIZE  # 3.84 million samples a second
PREFIX = 18
SYMBOL = SIZE + PREFIX
SUBCARRIERS = 240
SIGNAL = slice(56, 183)  # where the 127 of each synchronisation signal sit
PERIOD = int(RATE * 0.02)  # a cell repeats its block every 20 ms
BINS = (np.arange(SUBCARRIERS) - SUBCARRIERS // 2) % SIZE


@dataclass(frozen=True)
class Cell:
    identity: int = 17  # 0 to 1007
    index: int = 0  # which of up to 8 blocks, each in its own direction
    mib: message.Mib = message.Mib(frame=397, sib1=164)

    @property
    def n_id1(self) -> int:
        return self.identity // 3

    @property
    def n_id2(self) -> int:
        return self.identity % 3


# ANCHOR: layout
def places(identity: int):
    """(symbols, subcarriers) of the broadcast channel: the data's, and the pilots'."""
    channel = np.zeros((4, SUBCARRIERS), bool)
    channel[[1, 3]] = True
    channel[2, :48] = channel[2, 192:] = True
    pilots = np.zeros_like(channel)
    # Every fourth subcarrier, shifted by the cell's number so that neighbours' differ.
    pilots[:, identity % 4 :: 4] = True
    return np.nonzero(channel & ~pilots), np.nonzero(channel & pilots)


# ANCHOR_END: layout


def qpsk(bits):
    bits = np.asarray(bits)
    return ((1 - 2 * bits[0::2]) + 1j * (1 - 2 * bits[1::2])) / np.sqrt(2)


def pilot_values(identity: int, index: int):
    """The broadcast channel's 144 pilots, which also give away the block's index."""
    start = 2**11 * (index + 1) * (identity // 4 + 1) + 2**6 * (index + 1) + identity % 4
    return qpsk(gold(start, 288))


def grid(cell: Cell):
    """The block as symbols x subcarriers."""
    out = np.zeros((4, SUBCARRIERS), complex)
    out[0, SIGNAL] = pss(cell.n_id2)
    out[2, SIGNAL] = sss(cell.n_id1, cell.n_id2)
    data, pilots = places(cell.identity)
    out[data] = qpsk(message.encode(cell.mib, cell.identity))
    out[pilots] = pilot_values(cell.identity, cell.index)
    return out


def symbols_to_samples(values):
    """One OFDM symbol, with its prefix, for each row of 240 subcarriers."""
    spectra = np.zeros((len(values), SIZE), complex)
    spectra[:, BINS] = values
    blocks = np.fft.ifft(spectra) * np.sqrt(SIZE)
    return np.concatenate([blocks[:, -PREFIX:], blocks], axis=1).ravel()


def samples_to_grid(samples, start: int):
    """The four symbols' subcarriers, for a block that begins at start."""
    where = start + PREFIX + SYMBOL * np.arange(4)[:, None] + np.arange(SIZE)
    # Taken a little early, inside the prefix, to be safe from an echo.
    early = PREFIX // 3
    values = np.fft.fft(samples[where - early]) / np.sqrt(SIZE)
    ramp = np.exp(2j * np.pi * np.arange(SIZE) * early / SIZE)
    return (values * ramp)[:, BINS]
