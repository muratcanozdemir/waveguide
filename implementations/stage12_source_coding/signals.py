"""Stage 12 — source coding: quantisation, entropy, Huffman and Lempel-Ziv-Welch codes."""

from __future__ import annotations

import heapq

import numpy as np


def quantise(x, bits: int):
    """Uniform quantiser over [-1, 1]: the middle of the step that each sample falls in."""
    step = 2 / 2**bits
    index = np.clip(np.floor((np.asarray(x, dtype=float) + 1) / step), 0, 2**bits - 1)
    return -1 + step * (index + 0.5)


def mu_law(x, mu: float = 255):
    """Compress amplitudes in [-1, 1] so that quiet ones get finer steps."""
    x = np.asarray(x, dtype=float)
    return np.sign(x) * np.log1p(mu * np.abs(x)) / np.log1p(mu)


def mu_law_inverse(y, mu: float = 255):
    y = np.asarray(y, dtype=float)
    return np.sign(y) * np.expm1(np.abs(y) * np.log1p(mu)) / mu


def sqnr_db(x, quantised) -> float:
    """Signal to quantisation noise ratio."""
    x = np.asarray(x, dtype=float)
    return float(10 * np.log10(np.mean(x**2) / np.mean((x - quantised) ** 2)))


def entropy(probabilities) -> float:
    """Bits per symbol: -sum p log2 p."""
    p = np.asarray(probabilities, dtype=float)
    p = p[p > 0]
    return float(-np.sum(p * np.log2(p))) + 0.0


def huffman_code(weights: dict) -> dict:
    """Map each symbol to a bit string, shorter for larger weights. No word starts another."""
    if len(weights) == 1:
        return {symbol: "0" for symbol in weights}
    heap = [(weight, i, {symbol: ""}) for i, (symbol, weight) in enumerate(weights.items())]
    heapq.heapify(heap)
    count = len(heap)
    while len(heap) > 1:
        w0, _, low = heapq.heappop(heap)
        w1, _, high = heapq.heappop(heap)
        merged = {s: "0" + c for s, c in low.items()} | {s: "1" + c for s, c in high.items()}
        heapq.heappush(heap, (w0 + w1, count, merged))
        count += 1
    return heap[0][2]


def huffman_encode(message, code: dict) -> str:
    return "".join(code[symbol] for symbol in message)


def huffman_decode(bits: str, code: dict) -> list:
    symbols = {word: symbol for symbol, word in code.items()}
    out, word = [], ""
    for bit in bits:
        word += bit
        if word in symbols:
            out.append(symbols[word])
            word = ""
    if word:
        raise ValueError("the bits end inside a codeword")
    return out


def mean_length(probabilities: dict, code: dict) -> float:
    return sum(p * len(code[symbol]) for symbol, p in probabilities.items())


def lzw_encode(data: bytes) -> list[int]:
    """Lempel-Ziv-Welch: indices into a dictionary of strings that grows as the data goes by."""
    table = {bytes([i]): i for i in range(256)}
    phrase, out = b"", []
    for byte in data:
        longer = phrase + bytes([byte])
        if longer in table:
            phrase = longer
        else:
            out.append(table[phrase])
            table[longer] = len(table)
            phrase = bytes([byte])
    if phrase:
        out.append(table[phrase])
    return out


def lzw_decode(indices) -> bytes:
    """Rebuild the same dictionary from the indices alone."""
    table = [bytes([i]) for i in range(256)]
    out, previous = bytearray(), b""
    for index in indices:
        # An index one past the table names the phrase being built right now.
        phrase = table[index] if index < len(table) else previous + previous[:1]
        if previous:
            table.append(previous + phrase[:1])
        out += phrase
        previous = phrase
    return bytes(out)
