"""Stage 8 — distributions, random processes, autocorrelation, PSD and noise."""

from __future__ import annotations

import numpy as np

# SciPy is imported where it is used: the browser demos then need not download it.


def gaussian_pdf(x, mean: float = 0.0, std: float = 1.0):
    z = (np.asarray(x, dtype=float) - mean) / std
    return np.exp(-(z**2) / 2) / (std * np.sqrt(2 * np.pi))


def q_function(x):
    """Q(x) = P(Z > x) for a standard normal Z."""
    from scipy.special import erfc

    return 0.5 * erfc(np.asarray(x, dtype=float) / np.sqrt(2))


def rayleigh_pdf(r, sigma: float = 1.0):
    """Envelope of two independent N(0, sigma^2) components."""
    r = np.asarray(r, dtype=float)
    return np.where(r >= 0, r / sigma**2 * np.exp(-(r**2) / (2 * sigma**2)), 0.0)


def exponential_pdf(x, mean: float = 1.0):
    """The power of a Rayleigh envelope."""
    x = np.asarray(x, dtype=float)
    return np.where(x >= 0, np.exp(-x / mean) / mean, 0.0)


def autocorrelation(x, max_lag: int):
    """Biased estimate of R[m] = E[x[n + m] x*[n]] for m = 0..max_lag, from one realisation."""
    x = np.asarray(x)
    N = len(x)
    return np.array([np.vdot(x[: N - m], x[m:]) / N for m in range(max_lag + 1)])


def periodogram(x, segment: int):
    """Power spectral density in cycles per sample: averaged periodograms of disjoint segments."""
    x = np.asarray(x, dtype=float)
    blocks = x[: len(x) // segment * segment].reshape(-1, segment)
    return np.fft.rfftfreq(segment), np.mean(np.abs(np.fft.rfft(blocks)) ** 2, axis=0) / segment


def ar1(n: int, rho: float, rng):
    """Stationary AR(1) process with unit variance: R[m] = rho^|m|."""
    w = rng.standard_normal(n) * np.sqrt(1 - rho**2)
    x = np.empty(n)
    x[0] = rng.standard_normal()
    for i in range(1, n):
        x[i] = rho * x[i - 1] + w[i]
    return x


def ar1_psd(F, rho: float):
    """Fourier transform of rho^|m|."""
    return (1 - rho**2) / (1 - 2 * rho * np.cos(2 * np.pi * np.asarray(F)) + rho**2)


def add_awgn(x, snr_db: float, rng):
    """Add real white Gaussian noise so that signal power / noise power equals snr_db."""
    noise_power = np.mean(np.abs(x) ** 2) / 10 ** (snr_db / 10)
    return x + np.sqrt(noise_power) * rng.standard_normal(len(x))


def measured_snr_db(clean, noisy) -> float:
    return float(10 * np.log10(np.mean(np.abs(clean) ** 2) / np.mean(np.abs(noisy - clean) ** 2)))
