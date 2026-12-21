"""Stage 7 — amplitude modulation and demodulation.

The message m(t) is normalised to |m| <= 1. All signals are sampled at rate fs.
"""

from __future__ import annotations

import numpy as np


def am_modulate(m, t, fc: float, index: float = 0.5, amplitude: float = 1.0):
    """Conventional AM: A (1 + mu m(t)) cos(2 pi fc t)."""
    return amplitude * (1 + index * m) * np.cos(2 * np.pi * fc * t)


def dsb_sc_modulate(m, t, fc: float):
    """Double sideband, suppressed carrier: m(t) cos(2 pi fc t)."""
    return m * np.cos(2 * np.pi * fc * t)


def ideal_lowpass(x, fs: float, cutoff: float):
    """Zero every DFT bin above the cutoff. Ideal but not causal; fine for a recorded block."""
    X = np.fft.rfft(x)
    X[np.fft.rfftfreq(len(x), 1 / fs) > cutoff] = 0
    return np.fft.irfft(X, len(x))


def synchronous_demodulate(s, t, fs: float, fc: float, cutoff: float, phase_error: float = 0.0):
    """Multiply by a local carrier and low-pass. Returns (A(1 + mu m) or m) times cos(phase_error)."""
    return 2 * ideal_lowpass(s * np.cos(2 * np.pi * fc * t + phase_error), fs, cutoff)


def envelope_detect(s, fs: float, time_constant: float):
    """Diode and RC detector: follow peaks upward at once, decay exponentially between them."""
    decay = np.exp(-1 / (fs * time_constant))
    out = np.empty(len(s))
    level = 0.0
    for n, v in enumerate(s):
        level = max(v, level * decay)
        out[n] = level
    return out


def spectrum(x, fs: float):
    """Frequencies and one-sided line amplitudes of a block holding whole periods."""
    amplitude = np.abs(np.fft.rfft(x)) / len(x)
    amplitude[1:] *= 2
    if len(x) % 2 == 0:
        amplitude[-1] /= 2
    return np.fft.rfftfreq(len(x), 1 / fs), amplitude


def am_efficiency(index: float, message_power: float = 0.5) -> float:
    """Fraction of transmitted power in the sidebands: mu^2 P_m / (1 + mu^2 P_m).

    Assumes a zero-mean message. P_m = 0.5 is a unit sinusoid.
    """
    sideband = index**2 * message_power
    return sideband / (1 + sideband)
