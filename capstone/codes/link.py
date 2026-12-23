"""Every code at rate one half over the same noisy channel, and Shannon's limit for it."""

from __future__ import annotations

import numpy as np
from stage14_error_control.signals import conv_encode, viterbi_decode

from codes import ldpc, polar, turbo

K = 512


# ANCHOR: channel
def likelihoods(coded, ebn0_db: float, noise):
    """Send bits as -1 and +1 and return the log likelihood ratio of each on arrival.

    Eb/N0 counts energy per information bit, so a coded bit, one of two, gets half of it:
    the noise on each sample is larger for a code than for bits sent bare.
    """
    rate = K / len(coded) if len(coded) != K else 1.0
    variance = 1 / (2 * rate * 10 ** (ebn0_db / 10))
    received = 2 * np.asarray(coded) - 1 + np.sqrt(variance) * noise[: len(coded)]
    return 2 * received / variance


# ANCHOR_END: channel

# Name: (encode, decode). All carry K bits; the coded ones in about 2 K.
CODES = {
    "uncoded": (np.asarray, lambda llr: (llr > 0).astype(int)),
    "convolutional": (conv_encode, viterbi_decode),
    "LDPC": (ldpc.encode, lambda llr: ldpc.decode(llr)[0]),
    "turbo": (turbo.encode, lambda llr: turbo.decode(llr)[0]),
    "polar, SC": (polar.encode, lambda llr: polar.decode(llr, 1)),
    "polar, list of 8": (polar.encode, lambda llr: polar.decode(llr, 8)),
}


def errors(name: str, ebn0_db: float, blocks: int, seed: int = 0):
    """Fraction of bits and of blocks wrong. Every code meets the same noise."""
    encode, decode = CODES[name]
    rng = np.random.default_rng(seed)
    bits = frames = 0
    for _ in range(blocks):
        message = rng.integers(0, 2, K)
        noise = rng.standard_normal(turbo.LENGTH)
        wrong = int(np.sum(decode(likelihoods(encode(message), ebn0_db, noise)) != message))
        bits += wrong
        frames += wrong > 0
    return bits / (blocks * K), frames / blocks


def capacity(snr: float) -> float:
    """Bits per use that -1 and +1 in Gaussian noise can carry, at amplitude^2 / variance snr."""
    z = np.linspace(-10, 10, 4001)
    density = np.exp(-(z**2) / 2) / np.sqrt(2 * np.pi)
    llr = 2 * snr + 2 * np.sqrt(snr) * z
    return float(1 - np.sum(density * np.logaddexp(0, -llr)) * (z[1] - z[0]) / np.log(2))


def limit_db(rate: float = 0.5) -> float:
    """The least Eb/N0 at which any code of this rate can work, sending -1 and +1."""
    low, high = -2.0, 20.0
    for _ in range(50):
        middle = (low + high) / 2
        enough = capacity(2 * rate * 10 ** (middle / 10)) >= rate
        low, high = (low, middle) if enough else (middle, high)
    return high
