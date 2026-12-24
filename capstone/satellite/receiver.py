"""Finding the carrier that the satellite's motion has moved, following it, and reading frames.

Samples are one a symbol, after the matched filter, with the symbol clock taken as known.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from adaptive import coding
from codes import ldpc
from ofdm.modem import Config, soft_bits
from stage11_digital_modulation.signals import complex_noise

from satellite.budget import SYMBOL_RATE
from satellite.modcod import ModCod

PREAMBLE = 4096  # known symbols, for the first find
PILOTS = 16  # known symbols before and after each codeword


def known(length: int):
    """The known symbols: QPSK from a fixed generator."""
    return np.exp(0.5j * np.pi * (np.random.default_rng(length).integers(0, 4, length) + 0.5))


def turned(symbols, offset_hz: float, phase: float = 0.0, start: int = 0):
    """What a carrier error does: a steadily turning phase."""
    n = start + np.arange(len(symbols))
    return symbols * np.exp(1j * (2 * np.pi * offset_hz / SYMBOL_RATE * n + phase))


# ANCHOR: acquire
def acquire(received) -> float:
    """The carrier error from a known preamble: take away what was sent, and what is left is
    a single tone, found by FFT and a parabola through its peak.
    """
    tone = received * np.conj(known(len(received)))
    size = 4 * len(tone)
    power = np.abs(np.fft.fft(tone, size)) ** 2
    at = int(np.argmax(power))
    left, middle, right = np.log(power[[at - 1, at, (at + 1) % size]] + 1e-30)
    at = at + 0.5 * (left - right) / (left - 2 * middle + right)
    return float(((at + size / 2) % size - size / 2) * SYMBOL_RATE / size)


# ANCHOR_END: acquire


# ANCHOR: track
@dataclass
class Tracker:
    """An alpha-beta filter on the frequency: it predicts from the last value and its rate of
    change, then moves part of the way to each new measurement.
    """

    frequency: float
    rate: float = 0.0  # Hz a second
    alpha: float = 0.3
    beta: float = 0.05
    second_order: bool = True

    def step(self, measured: float, seconds: float) -> float:
        predicted = self.frequency + self.rate * seconds
        surprise = measured - predicted
        self.frequency = predicted + self.alpha * surprise
        if self.second_order:
            self.rate += self.beta * surprise / seconds
        return self.frequency


# ANCHOR_END: track


# ANCHOR: frame
def send_frame(bits, scheme: ModCod):
    """One codeword between two blocks of pilots."""
    order = coding.interleaver(scheme.code.n)
    labels = ldpc.encode(bits, scheme.code)[order].reshape(-1, scheme.bits_per_symbol)
    labels = labels @ (1 << np.arange(scheme.bits_per_symbol)[::-1])
    points = Config(bits_per_symbol=scheme.bits_per_symbol).points
    pilots = known(2 * PILOTS)
    return np.concatenate([pilots[:PILOTS], points[labels], pilots[PILOTS:]])


def read_frame(received, scheme: ModCod):
    """Take the carrier's remaining turn and the gain from the two pilot blocks, then decode."""
    pilots = known(2 * PILOTS)
    head = np.vdot(pilots[:PILOTS], received[:PILOTS]) / PILOTS
    tail = np.vdot(pilots[PILOTS:], received[-PILOTS:]) / PILOTS
    apart = scheme.symbols + PILOTS  # between the two blocks' middles
    turn = np.angle(tail * np.conj(head)) / apart
    middle = (PILOTS - 1) / 2
    ramp = np.exp(1j * turn * (np.arange(len(received)) - middle))
    gain = (head + tail * np.exp(-1j * turn * apart)) / 2
    equalised = (received / (gain * ramp))[PILOTS:-PILOTS]
    noise = np.mean(
        np.abs(received[:PILOTS] - head * np.exp(1j * turn * (np.arange(PILOTS) - middle)) * pilots[:PILOTS])
        ** 2
    )
    noise = max(noise / abs(gain) ** 2, 1e-4)

    points = Config(bits_per_symbol=scheme.bits_per_symbol).points
    likelihood = np.empty(scheme.code.n)
    likelihood[coding.interleaver(scheme.code.n)] = (
        soft_bits(equalised, np.ones(scheme.symbols), points) / noise
    )
    return ldpc.decode(likelihood, code=scheme.code)[0], equalised


# ANCHOR_END: frame


def through(symbols, snr_db: float, offset_hz: float, rng):
    """The channel: a carrier error, a phase nobody knows, and noise."""
    return turned(symbols, offset_hz, rng.uniform(0, 2 * np.pi)) + complex_noise(
        len(symbols), 10 ** (-snr_db / 10), rng
    )
