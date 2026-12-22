"""Stage 10 — digital modulation, detection, error rates and channel coding.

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


# Hamming (7,4) code, systematic form G = [I | P], H = [P^T | I].
_P = np.array([[1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
HAMMING_G = np.hstack([np.eye(4, dtype=int), _P])
HAMMING_H = np.hstack([_P.T, np.eye(3, dtype=int)])


def hamming_encode(bits):
    """Bits (length a multiple of 4) to 7-bit codewords."""
    return (np.asarray(bits).reshape(-1, 4) @ HAMMING_G % 2).ravel()


def hamming_decode(coded):
    """Correct up to one error per codeword from the syndrome, and return the data bits."""
    words = np.array(coded).reshape(-1, 7)
    syndromes = words @ HAMMING_H.T % 2
    for i, syndrome in enumerate(syndromes):
        if syndrome.any():
            words[i, np.argmax((HAMMING_H.T == syndrome).all(axis=1))] ^= 1
    return words[:, :4].ravel()


# Rate 1/2, constraint length 3 convolutional code, generators 7 and 5 (octal).
_GENERATORS = (0b111, 0b101)


def _branch(state: int, bit: int):
    register = (bit << 2) | state
    return register >> 1, [bin(register & g).count("1") % 2 for g in _GENERATORS]


def conv_encode(bits):
    """Encode and append two zero bits that return the encoder to state 0."""
    state, out = 0, []
    for bit in [*bits, 0, 0]:
        state, pair = _branch(state, int(bit))
        out += pair
    return np.array(out)


def viterbi_decode(received):
    """Maximum-likelihood decoding. Soft values are positive for a 1 and negative for a 0."""
    soft = np.asarray(received, dtype=float).reshape(-1, 2)
    metric = np.array([0.0, -np.inf, -np.inf, -np.inf])
    history = []
    for pair in soft:
        new, back = np.full(4, -np.inf), [None] * 4
        for state in range(4):
            for bit in (0, 1):
                nxt, out = _branch(state, bit)
                m = metric[state] + sum(r if o else -r for r, o in zip(pair, out, strict=True))
                if m > new[nxt]:
                    new[nxt], back[nxt] = m, (state, bit)
        metric = new
        history.append(back)
    state, bits = 0, []
    for back in reversed(history):
        state, bit = back[state]
        bits.append(bit)
    return np.array(bits[::-1][:-2])
