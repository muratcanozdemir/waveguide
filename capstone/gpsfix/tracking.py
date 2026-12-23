"""Staying locked to one satellite: a loop on its carrier and another on its code.

Each step takes one period of the code, about a millisecond, and compares the signal with
three copies of the code: early, on time and late.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gps.acquisition import CHIP_RATE, CHIPS, ca_code

from gpsfix.radio import CARRIER, PER_MS, SAMPLE_RATE

SPACING = 0.5  # chips between the early and late copies and the one on time
PLL_HZ = 18.0  # loop bandwidths
DLL_PULL_HZ = 8.0  # wide at first, to catch the code
DLL_HZ = 1.0  # then narrow, to measure it quietly
PULL_IN = 200  # periods


def fine_doppler(samples, prn: int, delay: float, doppler: float) -> float:
    """Improve on the search's Doppler shift, which is only good to 250 Hz.

    delay is where the code begins, in samples. Squaring each millisecond's correlation
    removes the message's sign, leaving a tone at twice the error.
    """
    n = np.arange(100 * PER_MS)
    chips = (n - delay) * (CHIP_RATE * (1 + doppler / CARRIER) / SAMPLE_RATE)
    code = 1 - 2 * ca_code(prn)[np.floor(chips).astype(np.int64) % CHIPS]
    wiped = samples[: len(n)] * code * np.exp(-2j * np.pi * doppler / SAMPLE_RATE * n)
    squared = wiped.reshape(100, PER_MS).sum(axis=1) ** 2
    spectrum = np.abs(np.fft.fft(squared, 4096))
    peak = np.fft.fftfreq(4096, 1e-3)[np.argmax(spectrum)]
    return doppler + float(peak) / 2


@dataclass
class Track:
    prn: int
    prompt: np.ndarray  # the on-time correlation of each period
    start: np.ndarray  # the sample, with fraction, at which each period of the code began
    doppler: np.ndarray  # Hz, after each period


# ANCHOR: loop
def track(samples, prn: int, delay: float, doppler: float) -> Track:
    """Follow one satellite from where the search found it to the end of the samples."""
    code = (1 - 2 * ca_code(prn)).astype(np.float32)
    code = np.concatenate([code[-1:], code, code[:1]])  # so that early and late may overhang
    position = float(delay)  # the sample at which the next period begins
    phase, frequency, smooth = 0.0, float(doppler), float(doppler)
    prompts, starts, dopplers = [], [], []
    while True:
        # The Doppler shift squeezes the code as it does the carrier.
        step = CHIP_RATE * (1 + smooth / CARRIER) / SAMPLE_RATE  # chips per sample
        first = int(np.ceil(position))
        end = position + CHIPS / step
        if end > len(samples):
            break
        n = np.arange(first, int(np.ceil(end)))
        chips = (n - position) * step
        turn = phase + 2 * np.pi * frequency / SAMPLE_RATE * (n - first)
        wiped = samples[n] * np.exp(-1j * turn)
        early, prompt, late = (
            np.dot(wiped, code[np.floor(chips + offset).astype(np.int64) + 1])
            for offset in (SPACING, 0.0, -SPACING)
        )
        period = len(n) / SAMPLE_RATE

        # Carrier: a Costas loop, blind to the sign that the message puts on the signal.
        error = np.arctan(prompt.imag / prompt.real) if prompt.real else 0.0
        natural = PLL_HZ / 0.53  # of a second-order loop with this noise bandwidth
        smooth += natural**2 * period * error / (2 * np.pi)
        frequency = smooth + 1.414 * natural * error / (2 * np.pi)
        phase = (turn[-1] + 2 * np.pi * frequency / SAMPLE_RATE) % (2 * np.pi)

        # Code: move towards the stronger of early and late. The carrier loop has taken care
        # of the motion, so a first-order loop is enough.
        behind = (abs(early) - abs(late)) / (abs(early) + abs(late)) * (1 - SPACING)
        bandwidth = DLL_PULL_HZ if len(starts) < PULL_IN else DLL_HZ
        shift = 4 * bandwidth * period * behind  # chips

        prompts.append(prompt)
        starts.append(position)
        dopplers.append(smooth)
        position = end - shift / step
    return Track(prn, np.array(prompts), np.array(starts), np.array(dopplers))


# ANCHOR_END: loop
