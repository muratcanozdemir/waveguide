"""A made-up broadcast: stereo sound and a name, as the IQ samples an SDR would deliver.

The baseband that frequency-modulates the carrier is the sum of the two channels, a 19 kHz
pilot, their difference on 38 kHz and the RDS bits on 57 kHz. All three carriers are cosines
of multiples of one phase.
"""

from __future__ import annotations

import numpy as np
from channel import awgn

from fm.rds import encode_name

MPX_RATE = 228_000  # Hz: 12 times the pilot, 192 times the RDS bit rate
UP = 4
IQ_RATE = UP * MPX_RATE  # what the radio samples
AUDIO_DOWN = 5
AUDIO_RATE = MPX_RATE // AUDIO_DOWN
PILOT = 19_000
RDS_BIT = 192  # samples of the baseband per RDS bit: 1187.5 bits a second
DEVIATION = 75_000  # Hz at full modulation
EMPHASIS = 50e-6  # seconds, as used in Europe
NEIGHBOUR = 200_000  # Hz to the next station


def filtered(x, rate: float, response):
    """x with its spectrum multiplied by response(frequency)."""
    x = np.asarray(x)
    spectrum = np.fft.fft(x) * response(np.fft.fftfreq(len(x), 1 / rate))
    out = np.fft.ifft(spectrum)
    return out if np.iscomplexobj(x) else out.real


def lowpass(x, rate: float, cutoff: float, edge: float):
    """Pass up to cutoff, nothing above cutoff + edge, a raised cosine between."""

    def response(f):
        over = np.clip((np.abs(f) - cutoff) / edge, 0, 1)
        return 0.5 + 0.5 * np.cos(np.pi * over)

    return filtered(x, rate, response)


def emphasis(f, seconds: float = EMPHASIS):
    """The treble boost before sending, undone by dividing on the way back."""
    return 1 + 2j * np.pi * f * seconds


def rds_wave(bits, samples: int):
    """The bits, over and over, differentially coded and each sent as up-down or down-up."""
    count = samples // RDS_BIT + 1
    repeated = np.resize(np.asarray(bits), count)
    level = 2 * np.bitwise_xor.accumulate(repeated) - 1
    shape = np.repeat([1.0, -1.0], RDS_BIT // 2)
    wave = (level[:, None] * shape).ravel()[:samples]
    return lowpass(wave, MPX_RATE, 2000, 800)


# ANCHOR: multiplex
def multiplex(left, right, name: str | None, pilot: bool = True):
    """The baseband of a broadcast from two channels of sound at the baseband's rate."""
    t = np.arange(len(left)) / MPX_RATE
    phase = 2 * np.pi * PILOT * t
    left, right = (filtered(ch, MPX_RATE, emphasis) for ch in (left, right))
    out = 0.9 * (left + right) / 2
    if pilot:
        out += 0.9 * (left - right) / 2 * np.cos(2 * phase) + 0.08 * np.cos(phase)
    if name is not None:
        out += 0.04 * rds_wave(encode_name(name), len(t)) * np.cos(3 * phase)
    return out


def modulate(baseband):
    """Frequency modulation: the baseband sets how fast the phase turns."""
    fine = np.fft.irfft(np.fft.rfft(baseband), UP * len(baseband)) * UP
    return np.exp(2j * np.pi * DEVIATION / IQ_RATE * np.cumsum(fine))


# ANCHOR_END: multiplex


def on_air(signal, rng, cnr_db: float = 40.0, error_hz: float = 0.0, neighbour_db: float | None = None):
    """What reaches the radio: the station, perhaps a louder one beside it, and noise.

    cnr_db is the station's power over the noise in the 200 kHz of its channel, and error_hz
    how far off the radio is tuned.
    """
    t = np.arange(len(signal)) / IQ_RATE
    total = np.asarray(signal, dtype=complex)
    if neighbour_db is not None:
        tone = np.cos(2 * np.pi * 800 * t[::UP])
        other = modulate(multiplex(tone, tone, None))
        total = total + 10 ** (neighbour_db / 20) * other * np.exp(2j * np.pi * NEIGHBOUR * t)
    total = total * np.exp(2j * np.pi * error_hz * t)
    return awgn(total, 10 ** (-cnr_db / 10) * IQ_RATE / NEIGHBOUR, rng)
