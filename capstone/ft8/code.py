"""77 bits of message, 14 of check and 83 of parity: the (174, 91) code of FT8."""

from __future__ import annotations

import numpy as np

from ft8.tables import CHECKS, GENERATOR

PAYLOAD, K, N = 77, 91, 174
POLYNOMIAL = 0x2757  # the 14-bit check

PARITY = np.array([[int(bit) for bit in f"{int(row, 16):096b}"[:K]] for row in GENERATOR])
_DEGREE = max(map(len, CHECKS))
_BITS = np.array([list(c) + [N] * (_DEGREE - len(c)) for c in CHECKS])  # N: a bit that is always 0
_USED = _BITS < N


# ANCHOR: crc
def crc14(bits) -> int:
    """The check of the 77 message bits, followed by five zeros."""
    register = 0
    for bit in [*(int(b) for b in bits), 0, 0, 0, 0, 0]:
        top = register >> 13 & 1
        register = (register << 1) & 0x3FFF
        if top ^ bit:
            register ^= POLYNOMIAL
    return register


def encode(payload):
    """The 174 bits sent for 77 bits of message."""
    check = crc14(payload)
    word = np.concatenate([payload, [check >> i & 1 for i in range(13, -1, -1)]]).astype(int)
    return np.concatenate([word, PARITY @ word % 2])


# ANCHOR_END: crc


# ANCHOR: decode
def decode(likelihood, iterations: int = 30):
    """Belief propagation on many words at once. likelihood is words x 174, positive for a 1.

    Returns the hard decisions and, for each word, whether they satisfy every parity check.
    """
    words = len(likelihood)
    # Inside, positive means 0. The extra column is the always-0 bit that pads short checks.
    channel = np.concatenate([-likelihood, np.full((words, 1), 30.0)], axis=1)
    to_bits = np.zeros((words, *_BITS.shape))
    total = channel.copy()
    bits = (total[:, :N] < 0).astype(int)
    done = np.zeros(words, bool)
    flat = _BITS.ravel()
    for _ in range(iterations):
        to_checks = np.tanh(np.clip(total[:, _BITS] - to_bits, -30, 30) / 2)
        to_checks = np.where(np.abs(to_checks) < 1e-9, 1e-9, to_checks)
        product = to_checks.prod(axis=2, keepdims=True)
        to_bits = 2 * np.arctanh(np.clip(product / to_checks, -1 + 1e-12, 1 - 1e-12))
        to_bits[:, ~_USED] = 0
        total = channel.copy()
        np.add.at(total, (slice(None), flat), to_bits.reshape(words, -1))
        now = (total[:, :N] < 0).astype(int)
        satisfied = passes(now)
        bits[~done] = now[~done]
        done |= satisfied
        if done.all():
            break
    return bits, done


def passes(bits):
    """For each word, whether every check adds up to an even number."""
    padded = np.concatenate([bits, np.zeros((len(bits), 1), int)], axis=1)
    return ~(padded[:, _BITS].sum(axis=2) % 2).any(axis=1)


# ANCHOR_END: decode
