"""Stage 1 — continuous- and discrete-time signals, complex exponentials, phasors.

All functions are pure NumPy and accept array-like time axes.
"""

from __future__ import annotations

import numpy as np


def unit_step(t):
    """Unit step u(t): 0 for t < 0, 1 for t >= 0 (u(0) = 1 by convention)."""
    return np.where(np.asarray(t) >= 0, 1.0, 0.0)


def unit_impulse_discrete(n):
    """Discrete unit impulse delta[n]: 1 at n = 0, otherwise 0."""
    return np.where(np.asarray(n) == 0, 1.0, 0.0)


def complex_exponential(t, freq_hz: float, phase_rad: float = 0.0, amplitude: float = 1.0):
    """x(t) = A * exp(j(2 pi f t + phi))."""
    t = np.asarray(t, dtype=float)
    return amplitude * np.exp(1j * (2 * np.pi * freq_hz * t + phase_rad))


def sinusoid(t, freq_hz: float, phase_rad: float = 0.0, amplitude: float = 1.0):
    """x(t) = A * cos(2 pi f t + phi), the real part of the complex exponential."""
    return np.real(complex_exponential(t, freq_hz, phase_rad, amplitude))


def phasor(freq_hz: float, phase_rad: float = 0.0, amplitude: float = 1.0) -> complex:
    """Phasor X = A * exp(j phi) for a sinusoid at frequency f (the t-dependence is implicit)."""
    return complex(amplitude * np.exp(1j * phase_rad))


def time_shift(x, t, t0: float):
    """Return y(t) = x(t - t0). Evaluates x on the shifted axis."""
    return x(np.asarray(t, dtype=float) - t0)


def time_scale(x, t, a: float):
    """Return y(t) = x(a t). a > 1 compresses in time, 0 < a < 1 stretches."""
    return x(a * np.asarray(t, dtype=float))


def time_reflect(x, t):
    """Return y(t) = x(-t)."""
    return x(-np.asarray(t, dtype=float))


def is_periodic(x, t, tol: float = 1e-9) -> bool:
    """Numerically test periodicity by checking whether x(t) repeats on a grid.

    Heuristic: checks x(t) == x(t + T) for the smallest T found by fundamental_period.
    Returns False if no period is found on the grid.
    """
    return fundamental_period(x, t, tol=tol) is not None


def fundamental_period(x, t, tol: float = 1e-9):
    """Smallest T > 0 (on the sampled axis) such that x(t) = x(t + T) for all t in the grid.

    Returns None if no period is found within half the observation window.
    """
    t = np.asarray(t, dtype=float)
    dt = t[1] - t[0]
    y = x(t)
    max_lag = len(t) // 2
    for lag in range(1, max_lag + 1):
        if np.allclose(y[:-lag], y[lag:], atol=tol):
            return lag * dt
    return None
