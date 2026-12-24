"""174 bits as 79 tones: eight tones 6.25 Hz apart, three bits each, and three markers."""

from __future__ import annotations

import numpy as np

FS = 12_000  # samples a second of audio
SYMBOL = 1920  # samples of one tone: 0.16 s
SPACING = FS / SYMBOL  # 6.25 Hz between tones
SYMBOLS = 79
SLOT = 15 * FS  # a transmission starts half a second into a 15 s slot
# The same seven tones at the start, middle and end say where a signal is (a Costas array).
COSTAS = (3, 1, 4, 0, 6, 5, 2)
MARKERS = (0, 36, 72)
DATA = [i for i in range(SYMBOLS) if not any(m <= i < m + 7 for m in MARKERS)]
GRAY = np.array([0, 1, 3, 2, 5, 6, 4, 7])  # the tone for each value of three bits
BT = 2.0  # how much the steps between tones are smoothed


# ANCHOR: tones
def tones(codeword):
    out = np.zeros(SYMBOLS, int)
    for marker in MARKERS:
        out[marker : marker + 7] = COSTAS
    out[DATA] = GRAY[np.asarray(codeword).reshape(-1, 3) @ (4, 2, 1)]
    return out


def waveform(symbols, base_hz: float):
    """The audio: the frequency glides from tone to tone, so the signal stays narrow (GFSK)."""
    t = np.arange(-SYMBOL, SYMBOL * 2) / SYMBOL - 0.5
    k = np.pi * np.sqrt(2 / np.log(2)) * BT
    # A Gaussian filter's answer to a pulse one symbol long, as a difference of two error
    # functions, each made here by adding up its bell curve.
    bell = np.exp(-((np.linspace(-6, 6, 4001)) ** 2))
    erf = np.cumsum(bell) / np.sum(bell) * 2 - 1
    pulse = (
        np.interp(k * (t + 0.5), np.linspace(-6, 6, 4001), erf)
        - np.interp(k * (t - 0.5), np.linspace(-6, 6, 4001), erf)
    ) / 2
    padded = np.concatenate([[symbols[0]], symbols, [symbols[-1]]])
    steps = np.zeros((len(padded) + 2) * SYMBOL)
    for i, tone in enumerate(padded):
        steps[i * SYMBOL : (i + 3) * SYMBOL] += tone * pulse
    frequency = base_hz + SPACING * steps[2 * SYMBOL : (2 + len(symbols)) * SYMBOL]
    wave = np.sin(2 * np.pi * np.cumsum(frequency) / FS)
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(SYMBOL // 8) / (SYMBOL // 8))
    wave[: len(ramp)] *= ramp
    wave[-len(ramp) :] *= ramp[::-1]
    return wave


# ANCHOR_END: tones
