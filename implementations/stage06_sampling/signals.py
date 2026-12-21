"""Stage 6 — sampling, aliasing, reconstruction and spectral replicas."""

from __future__ import annotations

import numpy as np


def sample(x, fs: float, duration: float):
    """Times n/fs for 0 <= n/fs < duration, and the samples x(n/fs)."""
    t = np.arange(int(round(duration * fs))) / fs
    return t, x(t)


def nyquist_rate(bandwidth_hz: float) -> float:
    """The sampling rate must exceed twice the highest frequency."""
    return 2 * bandwidth_hz


def is_aliased(highest_hz: float, fs: float) -> bool:
    """True when a component at highest_hz cannot be recovered at rate fs (including fs = 2 f)."""
    return fs <= nyquist_rate(highest_hz)


def alias_frequency(f: float, fs: float) -> float:
    """The frequency in [0, fs/2] that a real sinusoid at f looks like after sampling."""
    r = f % fs
    return min(r, fs - r)


def replica_frequencies(f: float, fs: float, f_max: float):
    """Where the lines of a sampled cosine at f appear: +-f + k fs, within |frequency| <= f_max."""
    k = np.arange(-int((f_max + abs(f)) // fs) - 1, int((f_max + abs(f)) // fs) + 2)
    lines = np.unique(np.concatenate([f + k * fs, -f + k * fs]))
    return lines[np.abs(lines) <= f_max]


def sinc_reconstruct(samples, fs: float, t):
    """Ideal interpolation: x(t) = sum of x[n] sinc(fs t - n). Truncated to the samples given."""
    n = np.arange(len(samples))
    return np.sinc(np.subtract.outer(np.asarray(t, dtype=float) * fs, n)) @ samples


def zero_order_hold(samples, fs: float, t):
    """Hold each sample until the next one, as a simple DAC does."""
    index = np.clip(np.floor(np.asarray(t, dtype=float) * fs + 1e-9).astype(int), 0, len(samples) - 1)
    return np.asarray(samples)[index]


def linear_interpolate(samples, fs: float, t):
    """Join neighbouring samples with straight lines."""
    return np.interp(t, np.arange(len(samples)) / fs, samples)
