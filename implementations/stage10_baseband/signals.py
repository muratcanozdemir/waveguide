"""Stage 10 — baseband transmission: line codes, pulse shaping and the matched filter."""

from __future__ import annotations

import numpy as np


def line_code(bits, name: str, samples_per_bit: int = 8):
    """'nrz', 'rz', 'manchester' (1 is low then high) or 'ami' (ones alternate in sign)."""
    bits = np.asarray(bits, dtype=int)
    half = samples_per_bit // 2
    first = np.arange(samples_per_bit) < half
    level = 2 * bits - 1
    if name == "nrz":
        shapes = np.repeat(level[:, None], samples_per_bit, axis=1)
    elif name == "rz":
        shapes = level[:, None] * first
    elif name == "manchester":
        shapes = level[:, None] * np.where(first, -1, 1)
    elif name == "ami":
        polarity = np.where(np.cumsum(bits) % 2 == 1, 1, -1)
        shapes = np.repeat((bits * polarity)[:, None], samples_per_bit, axis=1)
    else:
        raise ValueError(f"unknown line code {name!r}")
    return shapes.ravel().astype(float)


def spectrum(name: str, rng, n_bits: int = 64, n_blocks: int = 400, samples_per_bit: int = 8):
    """Averaged power spectrum of a line code on random bits: (frequency in bit rates, power)."""
    total = 0
    for _ in range(n_blocks):
        x = line_code(rng.integers(0, 2, n_bits), name, samples_per_bit)
        total = total + np.abs(np.fft.rfft(x)) ** 2
    frequency = np.fft.rfftfreq(n_bits * samples_per_bit, 1 / samples_per_bit)
    return frequency, total / (n_blocks * n_bits * samples_per_bit)


def rrc_pulse(beta: float, samples_per_symbol: int, span: int = 8):
    """Root-raised-cosine pulse of unit energy, span symbols on each side, 0 < beta <= 1."""
    t = np.arange(-span * samples_per_symbol, span * samples_per_symbol + 1) / samples_per_symbol
    with np.errstate(divide="ignore", invalid="ignore"):
        h = (np.sin(np.pi * t * (1 - beta)) + 4 * beta * t * np.cos(np.pi * t * (1 + beta))) / (
            np.pi * t * (1 - (4 * beta * t) ** 2)
        )
    h[t == 0] = 1 - beta + 4 * beta / np.pi
    h[np.isclose(np.abs(t), 1 / (4 * beta))] = (beta / np.sqrt(2)) * (
        (1 + 2 / np.pi) * np.sin(np.pi / (4 * beta)) + (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta))
    )
    return h / np.linalg.norm(h)


def shape(symbols, pulse, samples_per_symbol: int):
    """One pulse per symbol, scaled by it."""
    train = np.zeros(len(symbols) * samples_per_symbol)
    train[::samples_per_symbol] = symbols
    return np.convolve(train, pulse)


def matched_filter(received, pulse):
    """Correlate with the pulse. For white noise this gives the largest SNR at the sample time."""
    return np.convolve(received, pulse[::-1])


def symbol_samples(filtered, pulse, samples_per_symbol: int, n_symbols: int):
    """The matched filter's output once per symbol, past the delay of the two filters."""
    delay = len(pulse) - 1
    return filtered[delay : delay + n_symbols * samples_per_symbol : samples_per_symbol]


def eye_traces(x, samples_per_symbol: int, skip: int):
    """Pieces two symbols long, one per row, to draw on top of each other."""
    length = 2 * samples_per_symbol
    usable = x[skip : len(x) - skip]
    return usable[: len(usable) // length * length].reshape(-1, length)


def peak_distortion(pulse, samples_per_symbol: int) -> float:
    """Worst intersymbol interference after matched filtering, as a fraction of the wanted sample."""
    total = np.convolve(pulse, pulse[::-1])
    centre = len(pulse) - 1
    others = total[centre % samples_per_symbol :: samples_per_symbol]
    return float((np.sum(np.abs(others)) - abs(total[centre])) / abs(total[centre]))
