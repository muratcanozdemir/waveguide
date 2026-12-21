"""Stage 5 — FIR filters: frequency response, windowed-sinc design, filtering two ways.

Frequencies F are in cycles per sample, so 0.5 is the Nyquist frequency.
"""

from __future__ import annotations

import numpy as np


def frequency_response(h, F):
    """H(F) = sum over n of h[n] exp(-j 2 pi F n)."""
    h = np.asarray(h, dtype=float)
    return np.exp(-2j * np.pi * np.outer(np.atleast_1d(F), np.arange(len(h)))) @ h


def moving_average(length: int):
    """Averaging filter: a crude low-pass."""
    return np.full(length, 1.0 / length)


def lowpass(cutoff: float, taps: int):
    """Windowed-sinc low-pass with linear phase and unit gain at F = 0 (Hamming window)."""
    n = np.arange(taps) - (taps - 1) / 2
    h = 2 * cutoff * np.sinc(2 * cutoff * n) * np.hamming(taps)
    return h / h.sum()


def highpass(cutoff: float, taps: int):
    """Spectral inversion: delta minus low-pass. Needs an odd number of taps."""
    if taps % 2 == 0:
        raise ValueError("a high-pass by spectral inversion needs an odd number of taps")
    h = -lowpass(cutoff, taps)
    h[(taps - 1) // 2] += 1.0
    return h


def bandpass(low: float, high: float, taps: int):
    """Difference of two low-pass filters."""
    return lowpass(high, taps) - lowpass(low, taps)


def filter_time(x, h):
    """Filtering by convolution. Output length len(x) + len(h) - 1."""
    return np.convolve(x, h)


def filter_frequency(x, h):
    """Filtering by multiplying spectra, zero-padded so circular equals linear convolution."""
    n = len(x) + len(h) - 1
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n)


def continuous_response(h, f, fs: float):
    """Response seen by a continuous-time input of frequency f (Hz) in the chain C/D, FIR, D/C.

    Valid for |f| < fs/2.
    """
    return frequency_response(h, np.asarray(f, dtype=float) / fs)
