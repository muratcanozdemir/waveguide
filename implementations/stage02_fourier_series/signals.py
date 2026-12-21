"""Stage 2 — Fourier series analysis and synthesis of periodic signals.

A signal is a function of a time array. Coefficients are a complex array c of length
2K + 1 holding c[-K..K], so c[K] is the DC term.
"""

from __future__ import annotations

import numpy as np


def harmonics(K: int):
    """The harmonic numbers -K..K that go with a coefficient array."""
    return np.arange(-K, K + 1)


def fourier_coefficients(x, T0: float, K: int, samples: int = 4096):
    """Analysis: a_k = (1/T0) * integral over one period of x(t) exp(-j 2 pi k t / T0).

    The integral is a midpoint sum, so jumps between sample points cost little accuracy.
    """
    if samples <= 2 * K:
        raise ValueError("need more than 2K samples per period")
    t = (np.arange(samples) + 0.5) * T0 / samples
    k = harmonics(K)
    return np.exp(-2j * np.pi * np.outer(k, t) / T0) @ x(t) / samples


def synthesize(c, T0: float, t):
    """Synthesis: x_K(t) = sum of c[k] exp(j 2 pi k t / T0) for k = -K..K."""
    k = harmonics((len(c) - 1) // 2)
    return np.exp(2j * np.pi * np.outer(np.asarray(t, dtype=float), k) / T0) @ c


def spectrum(c, T0: float, floor: float = 1e-9):
    """Line spectrum: (frequency in Hz, amplitude, phase in rad) of each harmonic.

    Phase is set to 0 where the amplitude is below the floor, because it is only noise there.
    """
    k = harmonics((len(c) - 1) // 2)
    amplitude = np.abs(c)
    phase = np.where(amplitude > floor, np.angle(c), 0.0)
    return k / T0, amplitude, phase


def parseval_power(c) -> float:
    """Power carried by the kept harmonics: sum of |c[k]|^2."""
    return float(np.sum(np.abs(c) ** 2))


def square_wave(t, T0: float = 1.0):
    """+1 on the first half of each period, -1 on the second half."""
    return np.where(np.mod(t, T0) < T0 / 2, 1.0, -1.0)


def triangle_wave(t, T0: float = 1.0):
    """Even triangle wave: +1 at t = 0, -1 at t = T0/2."""
    return 4 * np.abs(np.mod(t, T0) / T0 - 0.5) - 1


def pulse_train(t, T0: float = 1.0, duty: float = 0.25):
    """Pulses of height 1 and width duty * T0, centred on multiples of T0."""
    u = np.mod(np.asarray(t, dtype=float) / T0 + 0.5, 1.0) - 0.5
    return np.where(np.abs(u) < duty / 2, 1.0, 0.0)
