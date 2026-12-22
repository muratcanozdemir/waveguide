"""Stage 9 — path loss, shadowing, multipath and small-scale fading."""

from __future__ import annotations

import numpy as np

# SciPy is imported where it is used: the browser demos then need not download it.

C = 299_792_458.0  # speed of light, m/s


def free_space_path_loss_db(distance_m, freq_hz: float):
    """Friis with isotropic antennas: 20 log10(4 pi d f / c)."""
    return 20 * np.log10(4 * np.pi * np.asarray(distance_m, dtype=float) * freq_hz / C)


def log_distance_path_loss_db(distance_m, freq_hz: float, exponent: float, d0: float = 1.0):
    """Free-space loss up to the reference distance d0, then 10 n log10(d / d0)."""
    d = np.asarray(distance_m, dtype=float)
    return free_space_path_loss_db(d0, freq_hz) + 10 * exponent * np.log10(d / d0)


def correlated_shadowing_db(distances_m, std_db: float, decorrelation_m: float, rng):
    """Gaussian shadowing in dB with correlation exp(-|delta d| / decorrelation_m) (Gudmundson)."""
    d = np.asarray(distances_m, dtype=float)
    x = np.empty(len(d))
    x[0] = rng.standard_normal()
    for i in range(1, len(d)):
        rho = np.exp(-abs(d[i] - d[i - 1]) / decorrelation_m)
        x[i] = rho * x[i - 1] + np.sqrt(1 - rho**2) * rng.standard_normal()
    return std_db * x


def outage_probability(mean_rx_dbm, threshold_dbm: float, std_db: float):
    """P(received power < threshold) under log-normal shadowing."""
    from scipy.special import erfc

    margin = np.asarray(mean_rx_dbm, dtype=float) - threshold_dbm
    return 0.5 * erfc(margin / (std_db * np.sqrt(2)))


def rms_delay_spread(delays_s, powers):
    """Standard deviation of delay, weighted by path power (linear units)."""
    t, p = np.asarray(delays_s, dtype=float), np.asarray(powers, dtype=float)
    p = p / p.sum()
    mean = np.sum(p * t)
    return float(np.sqrt(np.sum(p * (t - mean) ** 2)))


def coherence_bandwidth_hz(delay_spread_s: float) -> float:
    """Rule of thumb B_c = 1 / (5 sigma_tau): frequency correlation about 0.5."""
    return 1 / (5 * delay_spread_s)


def doppler_shift_hz(speed_mps: float, freq_hz: float) -> float:
    """Maximum Doppler shift f_D = v f / c."""
    return speed_mps * freq_hz / C


def coherence_time_s(doppler_hz: float) -> float:
    """Rule of thumb T_c = 0.423 / f_D."""
    return 0.423 / doppler_hz


def classify_channel(signal_bandwidth_hz, symbol_time_s, delay_spread_s, doppler_hz):
    """('flat' or 'frequency-selective', 'slow' or 'fast'), using the rules of thumb above."""
    flat = signal_bandwidth_hz < coherence_bandwidth_hz(delay_spread_s)
    slow = symbol_time_s < coherence_time_s(doppler_hz)
    return ("flat" if flat else "frequency-selective", "slow" if slow else "fast")


def channel_frequency_response(delays_s, gains, f_hz):
    """H(f) = sum of g_i exp(-j 2 pi f tau_i)."""
    return np.exp(-2j * np.pi * np.outer(f_hz, delays_s)) @ np.asarray(gains)


def rician_pdf(r, k_factor: float, mean_power: float = 1.0):
    """Envelope density with K = line-of-sight power / scattered power. K = 0 is Rayleigh."""
    from scipy.special import i0e

    r = np.asarray(r, dtype=float)
    s = np.sqrt(k_factor * mean_power / (k_factor + 1))  # line-of-sight amplitude
    var = mean_power / (2 * (k_factor + 1))  # scattered power per dimension
    z = r * s / var
    # i0e(z) = I0(z) exp(-z), which keeps the product finite for large K.
    return np.where(r >= 0, r / var * np.exp(-((r - s) ** 2) / (2 * var)) * i0e(z), 0.0)


def fading_process(t, doppler_hz: float, rng, k_factor: float = 0.0, paths: int = 64):
    """Complex channel gain with unit mean power: Clarke's sum of scattered plane waves.

    Each path arrives at a random angle and phase. K > 0 adds a line-of-sight path.
    """
    t = np.asarray(t, dtype=float)
    angle = rng.uniform(0, 2 * np.pi, paths)
    phase = rng.uniform(0, 2 * np.pi, paths)
    scatter = np.exp(1j * (2 * np.pi * doppler_hz * np.outer(t, np.cos(angle)) + phase)).sum(axis=1)
    los = np.exp(1j * 2 * np.pi * doppler_hz * t * np.cos(np.pi / 4))
    return np.sqrt(k_factor / (k_factor + 1)) * los + scatter / np.sqrt(paths * (k_factor + 1))
