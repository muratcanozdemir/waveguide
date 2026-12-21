"""Stage 3 — Fourier transform by numerical integration, and rational Laplace / Z-transforms.

The transform variable is frequency f in Hz: X(f) = integral of x(t) exp(-j 2 pi f t) dt.
"""

from __future__ import annotations

import numpy as np


def ctft(x, t, f):
    """X(f) from samples of x on the uniform grid t (trapezoidal rule)."""
    t = np.asarray(t, dtype=float)
    kernel = np.exp(-2j * np.pi * np.outer(np.asarray(f, dtype=float), t))
    return np.trapezoid(kernel * x(t), t, axis=1)


def inverse_ctft(X, f, t):
    """x(t) from samples of X on the uniform grid f."""
    f = np.asarray(f, dtype=float)
    kernel = np.exp(2j * np.pi * np.outer(np.asarray(t, dtype=float), f))
    return np.trapezoid(kernel * X, f, axis=1)


def rect(t, width: float = 1.0):
    """1 for |t| < width/2, 1/2 at the edges, 0 outside."""
    u = np.abs(np.asarray(t, dtype=float)) / width
    return np.where(np.isclose(u, 0.5), 0.5, np.where(u < 0.5, 1.0, 0.0))


def rect_spectrum(f, width: float = 1.0):
    """Closed form for rect: width * sinc(width f), with sinc(u) = sin(pi u)/(pi u)."""
    return width * np.sinc(width * np.asarray(f, dtype=float))


def exponential(t, a: float):
    """One-sided decaying exponential exp(-a t) u(t)."""
    t = np.asarray(t, dtype=float)
    return np.where(t >= 0, np.exp(-a * np.maximum(t, 0)), 0.0)


def exponential_spectrum(f, a: float):
    """Closed form for exp(-a t) u(t), a > 0: 1 / (a + j 2 pi f)."""
    return 1 / (a + 2j * np.pi * np.asarray(f, dtype=float))


def rational(s, zeros, poles, gain: float = 1.0):
    """H(s) = gain * prod(s - zeros) / prod(s - poles). Also used for H(z)."""
    s = np.asarray(s, dtype=complex)
    num = np.full(s.shape, gain, dtype=complex)
    den = np.ones(s.shape, dtype=complex)
    for z in zeros:
        num *= s - z
    for p in poles:
        den *= s - p
    return num / den


def laplace_is_stable(poles) -> bool:
    """A causal rational H(s) is stable when every pole has a negative real part."""
    return all(np.real(p) < 0 for p in poles)


def z_is_stable(poles) -> bool:
    """A causal rational H(z) is stable when every pole is inside the unit circle."""
    return all(abs(p) < 1 for p in poles)


def inverse_z(b, a, n_samples: int):
    """First n samples of the causal inverse of H(z) = B(z)/A(z) in powers of z^-1.

    This runs the difference equation on a unit impulse, i.e. long division.
    """
    h = np.zeros(n_samples)
    for n in range(n_samples):
        acc = b[n] if n < len(b) else 0.0
        acc -= sum(a[k] * h[n - k] for k in range(1, len(a)) if n >= k)
        h[n] = acc / a[0]
    return h
