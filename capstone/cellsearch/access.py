"""Random access: a phone asks to be let in, and the cell learns how far away it is.

The preamble is a Zadoff-Chu sequence of 839 values on subcarriers 1.25 kHz apart (TS 38.211,
format 0). Cyclic shifts of one sequence do not correlate, so each shift is a different
preamble, and a late arrival moves the correlation's peak along its own shift's window.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from cellsearch.sequences import zadoff_chu

LENGTH = 839
SPACING = 1.25e3  # Hz
DURATION = 1 / SPACING  # 800 microseconds
SHIFT = 119  # samples between preambles of one root: room for a cell of about 16 km
PREAMBLES = 64
LIGHT = 299_792_458.0
STEP = 16 * 64 / (2048 * 15e3 * 64)  # the timing advance's unit at 15 kHz, seconds (TS 38.213)
THRESHOLD = 14.0  # over the average: noise alone crosses it rarely


def parts(preamble: int):
    """The root and the shift of a preamble: seven shifts to a root."""
    per_root = LENGTH // SHIFT
    return 1 + preamble // per_root, (preamble % per_root) * SHIFT


def max_range() -> float:
    """The farthest phone whose peak stays in its own window, metres: there and back."""
    return SHIFT / (LENGTH * SPACING) * LIGHT / 2


# ANCHOR: send
def arrive(preamble: int, distance_m: float, gain: complex = 1.0):
    """The preamble as the cell hears it, the round trip late: a phase that turns with frequency."""
    root, shift = parts(preamble)
    spectrum = np.fft.fft(np.roll(zadoff_chu(root, LENGTH), -shift)) / np.sqrt(LENGTH)
    delay = 2 * distance_m / LIGHT
    k = np.fft.fftfreq(LENGTH, 1 / LENGTH)
    return gain * np.fft.ifft(spectrum * np.exp(-2j * np.pi * k * SPACING * delay)) * np.sqrt(LENGTH)


# ANCHOR_END: send


@dataclass
class Heard:
    preamble: int
    delay: float  # seconds, there and back
    height: float  # the peak over the average

    @property
    def advance(self) -> int:
        """The command sent back: how much earlier to transmit, in the standard's steps."""
        return round(self.delay / STEP)

    @property
    def distance_m(self) -> float:
        return self.delay * LIGHT / 2


# ANCHOR: detect
def detect(received):
    """Correlate with every root at once through the FFT, and look in each shift's window."""
    spectrum = np.fft.fft(received)
    heard = []
    roots = range(1, parts(PREAMBLES - 1)[0] + 1)
    for root in roots:
        product = spectrum * np.conj(np.fft.fft(zadoff_chu(root, LENGTH)))
        # Four times as many points, to place the peak between samples.
        padded = np.zeros(4 * LENGTH, complex)
        half = LENGTH // 2 + 1
        padded[:half], padded[-(LENGTH - half) :] = product[:half], product[half:]
        power = np.abs(np.fft.ifft(padded)) ** 2
        average = np.median(power) / np.log(2)
        for preamble in range(PREAMBLES):
            its_root, shift = parts(preamble)
            if its_root != root:
                continue
            # A shifted sequence that is late by d peaks at d - shift; a little early is allowed.
            window = (np.arange(-8, 4 * SHIFT - 8) - 4 * shift) % (4 * LENGTH)
            at = int(np.argmax(power[window]))
            peak = window[at]
            height = float(power[peak] / average)
            # Between the samples a strong peak has side lobes, which can fall in the next
            # shift's window: a preamble of its own stands above everything near it.
            nearby = power[np.arange(peak - 40, peak + 41) % (4 * LENGTH)]
            if height > THRESHOLD and power[peak] > 0.1 * nearby.max():
                heard.append(Heard(preamble, max(at - 8, 0) / (4 * LENGTH * SPACING), height))
    return heard


# ANCHOR_END: detect


def receive(phones, snr_db: float, rng):
    """phones is (preamble, distance, gain) for each; snr_db is per sample, of a gain of 1."""
    total = sum((arrive(*phone) for phone in phones), np.zeros(LENGTH, complex))
    noise = rng.standard_normal(LENGTH) + 1j * rng.standard_normal(LENGTH)
    return total + noise * np.sqrt(10 ** (-snr_db / 10) / 2)


def collision_chance(phones: int, preambles: int = PREAMBLES) -> float:
    """That a given phone's preamble is also picked by another, asking at the same moment."""
    return 1 - (1 - 1 / preambles) ** (phones - 1)
