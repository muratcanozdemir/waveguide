"""Error correction for the link: long low-density parity-check codewords, decided softly.

The codewords fill the symbols that are neither training nor pilots, in both polarisations,
and their bits are shuffled over all of them, so that a burst is shared among the words.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from codes import ldpc
from ofdm.modem import soft_bits

# By rate: a code of 6144 bits. Real links spend 15 to 27 % of the line on parity.
CODES = {
    "5/6": ldpc.Shape(4, 24, (3,) * 20, 256),
    "3/4": ldpc.Shape(6, 24, (5,) * 4 + (3,) * 14, 256),
}


@dataclass
class Coded:
    labels: np.ndarray  # the symbols to send, 2 rows
    data: np.ndarray  # the information bits, one row to a codeword


def _order(count: int):
    return np.random.default_rng(count).permutation(count)


# ANCHOR: encode
def encode(payload, width: int, rate: str, rng):
    """Labels for every symbol: codewords where payload is true, random ones elsewhere."""
    if rate not in CODES:
        raise ValueError(f"code must be one of {', '.join(CODES)}")
    code = CODES[rate]
    labels = rng.integers(0, 1 << width, payload.shape)
    room = int(payload.sum()) * width
    words = room // code.n
    if not words:
        raise ValueError(f"need room for at least one codeword of {code.n} bits")
    data = rng.integers(0, 2, (words, code.k))
    bits = rng.integers(0, 2, room)  # what no whole codeword fills stays random
    bits[: words * code.n] = np.concatenate([ldpc.encode(word, code) for word in data])
    shuffled = bits[_order(room)]
    labels[payload] = shuffled.reshape(-1, width) @ (1 << np.arange(width)[::-1])
    return Coded(labels, data)


# ANCHOR_END: encode


# ANCHOR: decode
def decode(symbols, points, rate: str, words: int):
    """The information bits of each codeword, from the received payload symbols.

    symbols are the payload's, in the order encode() filled them: along one row, then the other.
    """
    code = CODES[rate]
    values = symbols.ravel()
    soft = soft_bits(values, np.ones(len(values)), points)
    likelihood = np.empty(len(soft))
    likelihood[_order(len(soft))] = soft
    return np.stack(
        [ldpc.decode(likelihood[i * code.n : (i + 1) * code.n], code=code)[0] for i in range(words)]
    )


# ANCHOR_END: decode
