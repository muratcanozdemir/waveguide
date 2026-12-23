"""Stage 11 — digital modulation, detection and error rates.

Constellations have unit average symbol energy, and point i carries the bits of i.
"""

from __future__ import annotations

import numpy as np

# SciPy is imported where it is used: the browser demos then need not download it.


def q_function(x):
    from scipy.special import erfc

    return 0.5 * erfc(np.asarray(x, dtype=float) / np.sqrt(2))


def _gray_pam(M: int):
    """Amplitudes -(M-1), ..., (M-1) in steps of 2, ordered so neighbours differ in one bit."""
    levels = np.empty(M)
    for position in range(M):
        levels[position ^ (position >> 1)] = 2 * position - (M - 1)
    return levels


def constellation(scheme: str, M: int):
    """'psk' (any power of two) or 'qam' (square: 4, 16, 64), Gray labelled."""
    if scheme == "psk":
        if M == 2:
            return np.array([-1 + 0j, 1 + 0j])
        points = np.empty(M, complex)
        for position in range(M):
            points[position ^ (position >> 1)] = np.exp(1j * (2 * np.pi * position / M + np.pi / M))
        return points
    if scheme == "qam":
        side = int(round(np.sqrt(M)))
        if side * side != M or side < 2:
            raise ValueError("square QAM needs M = 4, 16, 64, ...")
        levels = _gray_pam(side)
        points = np.array([levels[i // side] + 1j * levels[i % side] for i in range(M)])
        return points / np.sqrt(np.mean(np.abs(points) ** 2))
    raise ValueError(f"unknown scheme {scheme!r}")


def detect(received, points):
    """Maximum likelihood in AWGN with equal priors: the nearest constellation point."""
    return np.argmin(np.abs(np.asarray(received)[:, None] - points[None, :]), axis=1)


def ber_bpsk(ebn0):
    """Coherent BPSK (and Gray QPSK) over AWGN: Q(sqrt(2 Eb/N0)). ebn0 is linear."""
    return q_function(np.sqrt(2 * np.asarray(ebn0, dtype=float)))


def ser_psk(esn0, M: int):
    """Exact for M = 2 and 4; the usual nearest-neighbour approximation above."""
    esn0 = np.asarray(esn0, dtype=float)
    if M == 2:
        return q_function(np.sqrt(2 * esn0))
    if M == 4:
        q = q_function(np.sqrt(esn0))
        return 2 * q - q**2
    return 2 * q_function(np.sqrt(2 * esn0) * np.sin(np.pi / M))


def ser_qam(esn0, M: int):
    """Exact symbol error rate of square M-QAM."""
    p = 2 * (1 - 1 / np.sqrt(M)) * q_function(np.sqrt(3 * np.asarray(esn0, dtype=float) / (M - 1)))
    return 1 - (1 - p) ** 2


def ber_bpsk_rayleigh(mean_ebn0):
    """BPSK BER averaged over flat Rayleigh fading with perfect channel knowledge."""
    g = np.asarray(mean_ebn0, dtype=float)
    return 0.5 * (1 - np.sqrt(g / (1 + g)))


def complex_noise(n: int, n0: float, rng):
    """Circular complex Gaussian noise with E|n|^2 = n0."""
    return np.sqrt(n0 / 2) * (rng.standard_normal(n) + 1j * rng.standard_normal(n))


def simulate_ser_ber(points, ebn0_db: float, n_symbols: int, rng, rayleigh: bool = False):
    """Monte Carlo symbol and bit error rates of a constellation."""
    bits = int(np.log2(len(points)))
    n0 = 1 / (bits * 10 ** (ebn0_db / 10))
    sent = rng.integers(0, len(points), n_symbols)
    h = complex_noise(n_symbols, 1.0, rng) if rayleigh else 1.0
    received = h * points[sent] + complex_noise(n_symbols, n0, rng)
    got = detect(received / h, points)
    wrong_bits = sum(int(np.sum(((sent ^ got) >> b) & 1)) for b in range(bits))
    return float(np.mean(sent != got)), wrong_bits / (bits * n_symbols)


def ber_dbpsk(ebn0):
    """Differentially detected BPSK over AWGN, no carrier phase needed: exp(-Eb/N0) / 2."""
    return 0.5 * np.exp(-np.asarray(ebn0, dtype=float))


def ber_fsk(ebn0, coherent: bool = False):
    """Binary orthogonal FSK: Q(sqrt(Eb/N0)) coherent, exp(-Eb/(2 N0)) / 2 noncoherent."""
    ebn0 = np.asarray(ebn0, dtype=float)
    return q_function(np.sqrt(ebn0)) if coherent else 0.5 * np.exp(-ebn0 / 2)


def dpsk_modulate(bits):
    """A 1 turns the phase half a circle, a 0 leaves it. The first symbol is the reference."""
    return np.concatenate([[1.0], np.cumprod(1 - 2 * np.asarray(bits))]).astype(complex)


def dpsk_demodulate(received):
    """Compare each symbol with the one before."""
    r = np.asarray(received)
    return (np.real(r[1:] * np.conj(r[:-1])) < 0).astype(int)


def simulate_fsk(ebn0_db: float, n_bits: int, rng):
    """Noncoherent binary FSK: two correlators, and the one with more energy wins."""
    bits = rng.integers(0, 2, n_bits)
    n0 = 10 ** (-ebn0_db / 10)
    branches = complex_noise(2 * n_bits, n0, rng).reshape(n_bits, 2)
    branches[np.arange(n_bits), bits] += np.exp(2j * np.pi * rng.random(n_bits))  # unknown phase
    return float(np.mean(np.argmax(np.abs(branches), axis=1) != bits))


def fsk_waveform(bits, samples_per_bit: int = 32, index: float = 0.5, carrier: float = 2.0):
    """Continuous-phase FSK at complex baseband plus a slow carrier, for plotting.

    The two tones are index bit rates apart. index = 0.5 is minimum-shift keying (MSK).
    """
    steps = np.repeat(2 * np.asarray(bits) - 1, samples_per_bit)
    phase = np.cumsum(np.pi * index * steps / samples_per_bit)
    t = np.arange(len(steps)) / samples_per_bit
    return np.exp(1j * (2 * np.pi * carrier * t + phase))
