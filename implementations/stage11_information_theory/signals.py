"""Stage 11 — channel capacity: AWGN, fading (ergodic, outage, water-filling)."""

from __future__ import annotations

import numpy as np

# SciPy is imported where it is used: the browser demos then need not download it.


def spectral_efficiency(snr):
    """AWGN capacity per hertz, log2(1 + SNR) bit/s/Hz. SNR is linear."""
    return np.log2(1 + np.asarray(snr, dtype=float))


def capacity_awgn(bandwidth_hz, power_w: float, n0: float):
    """C = B log2(1 + P / (N0 B)) bit/s."""
    b = np.asarray(bandwidth_hz, dtype=float)
    return b * spectral_efficiency(power_w / (n0 * b))


def min_ebn0(efficiency):
    """Smallest linear Eb/N0 that allows the given bit/s/Hz: (2^eta - 1) / eta."""
    eta = np.asarray(efficiency, dtype=float)
    return np.expm1(eta * np.log(2)) / eta


def ergodic_capacity_rayleigh(mean_snr):
    """E[log2(1 + g)] for exponential g: exp(1/m) E1(1/m) / ln 2. Receiver knows the channel."""
    from scipy.special import exp1

    x = 1 / np.asarray(mean_snr, dtype=float)
    # exp(x) overflows below about -28.5 dB, so use the asymptotic series of exp(x) E1(x) there.
    small = np.minimum(x, 500.0)
    large = np.maximum(x, 500.0)
    series = (1 - 1 / large + 2 / large**2 - 6 / large**3) / large
    return np.where(x < 500, np.exp(small) * exp1(small), series)[()] / np.log(2)


def outage_capacity_rayleigh(mean_snr, outage: float):
    """Largest rate (bit/s/Hz) whose outage probability over Rayleigh fading is at most outage."""
    threshold = -np.asarray(mean_snr, dtype=float) * np.log1p(-outage)
    return spectral_efficiency(threshold)


def water_filling(gains, total_power: float):
    """Powers p_i = max(0, level - 1/g_i) with sum p_i = total_power, for parallel channels.

    gains are each channel's SNR per unit power.
    """
    inverse = 1 / np.asarray(gains, dtype=float)
    ordered = np.sort(inverse)
    for active in range(len(ordered), 0, -1):
        level = (total_power + ordered[:active].sum()) / active
        if level > ordered[active - 1]:
            break
    return np.maximum(level - inverse, 0.0)


def capacity_water_filling(mean_snr: float, gains) -> float:
    """Capacity over equally likely fading states when the transmitter also knows the channel.

    gains are samples of the power gain with mean about 1; the average power is constrained.
    """
    g = mean_snr * np.asarray(gains, dtype=float)
    p = water_filling(g, float(len(g)))
    return float(np.mean(np.log2(1 + p * g)))


def snr_gap_db(efficiency: float, ber: float) -> float:
    """Extra Eb/N0 that uncoded Gray QPSK/BPSK needs beyond the Shannon limit, in dB."""
    from scipy.special import erfcinv

    needed = float(erfcinv(2 * ber)) ** 2  # inverts BER = Q(sqrt(2 Eb/N0))
    return float(10 * np.log10(needed / min_ebn0(efficiency)))
