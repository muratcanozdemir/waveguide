"""Between the modem's complex baseband and a real audio signal.

The OFDM signal is about 5 kHz wide around zero. It is interpolated to the audio rate and put
on a carrier: the real part goes on the cosine and the imaginary part on the sine (Stage 7).
"""

from __future__ import annotations

import numpy as np
from stage07_modulation.signals import ideal_lowpass

FS = 48_000  # audio samples per second
UP = 8  # audio samples per baseband sample, so the baseband runs at 6 kHz
CARRIER = 6_000.0  # Hz; the signal then lies between about 3.5 and 8.5 kHz
CUTOFF = FS / UP / 2  # half the baseband rate


def _lowpass(z, cutoff: float):
    return ideal_lowpass(z.real, FS, cutoff) + 1j * ideal_lowpass(z.imag, FS, cutoff)


# ANCHOR: passband
def to_audio(baseband):
    """Real audio samples carrying the complex baseband signal."""
    stuffed = np.zeros(len(baseband) * UP, complex)
    stuffed[::UP] = baseband
    smooth = UP * _lowpass(stuffed, CUTOFF)  # remove the images that the zeros create
    t = np.arange(len(smooth)) / FS
    return np.sqrt(2) * (smooth * np.exp(2j * np.pi * CARRIER * t)).real


def to_baseband(audio):
    """Mix down with both carriers, remove what lands at twice the carrier, and keep 1 in UP."""
    audio = np.asarray(audio, dtype=float)
    t = np.arange(len(audio)) / FS
    mixed = np.sqrt(2) * audio * np.exp(-2j * np.pi * CARRIER * t)
    return _lowpass(mixed, CUTOFF)[::UP]


# ANCHOR_END: passband
