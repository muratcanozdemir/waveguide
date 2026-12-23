"""The tones as audio, and a band of the radio spectrum with stations in it.

Audio is real, at 12 kHz. Signal to noise ratios are against the noise in 2500 Hz, the
convention of weak-signal modes.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import erf, log, pi, sqrt

import numpy as np

from weaksignal.message import tones

RATE = 12_000
SYMBOL = 1920  # samples, 160 ms
SPACING = RATE / SYMBOL  # Hz between tones: 6.25
SLOT = 15 * RATE  # samples in a slot
REFERENCE = 2500  # Hz
SMOOTH = 2.0  # bandwidth-time product of the filter on the frequency


def pulse():
    """One symbol's worth of frequency, its edges rounded by a Gaussian filter."""
    k = pi * sqrt(2 / log(2)) * SMOOTH
    t = np.arange(-SYMBOL, 2 * SYMBOL) / SYMBOL - 0.5
    return np.array([0.5 * (erf(k * (x + 0.5)) - erf(k * (x - 0.5))) for x in t])


# ANCHOR: modulate
def modulate(symbols, frequency: float):
    """The phase of the tones, sample by sample, as a complex signal of unit size.

    The frequency glides from tone to tone instead of jumping, and the phase never breaks,
    which keeps the signal within about 50 Hz.
    """
    # Hold the first and last tones over the edges.
    padded = np.concatenate([[symbols[0]], symbols, [symbols[-1]]])
    train = np.zeros(len(padded) * SYMBOL)
    train[::SYMBOL] = padded
    shape = pulse()
    size = len(train) + len(shape)
    smooth = np.fft.irfft(np.fft.rfft(train, size) * np.fft.rfft(shape, size), size)
    start = 2 * SYMBOL
    tone = smooth[start : start + len(symbols) * SYMBOL]
    phase = 2 * np.pi * np.cumsum(frequency + SPACING * tone) / RATE
    return np.exp(1j * phase)


# ANCHOR_END: modulate


@dataclass(frozen=True)
class Station:
    text: str
    frequency: float  # Hz of the lowest tone
    start: float  # seconds into the slot
    snr_db: float


def amplitude(snr_db: float) -> float:
    """Of a tone, over white noise of unit variance, for this ratio in 2500 Hz."""
    noise = REFERENCE / (RATE / 2)
    return float(np.sqrt(2 * noise * 10 ** (snr_db / 10)))


def band(stations, rng):
    """One slot of audio: every station at once, and white noise of unit variance."""
    audio = rng.standard_normal(SLOT)
    for s in stations:
        wave = modulate(tones(s.text), s.frequency)
        first = int(round(s.start * RATE))
        turn = np.exp(2j * np.pi * rng.uniform())
        audio[first : first + len(wave)] += amplitude(s.snr_db) * np.real(turn * wave)[: SLOT - first]
    return audio
