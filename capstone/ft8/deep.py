"""A second, closer look at the places where the first reading failed.

Each is brought down to 200 samples a second, its frequency and start are measured finely from
the markers, and its symbols are judged one, two and three at a time. A word that still does
not check is searched for among those near the most trustworthy bits (ordered statistics).
"""

from __future__ import annotations

from itertools import combinations

import numpy as np

from ft8 import code
from ft8.radio import COSTAS, DATA, FS, GRAY, MARKERS, SYMBOL

RATE = 200  # samples a second after bringing a signal down
STEP = FS // RATE
PER_SYMBOL = SYMBOL // STEP  # 32
LENGTH = 20 * FS  # the slot and what may hang over it
_WHERE = np.array([m + i for m in MARKERS for i in range(7)])
_TONE = np.array([t for _ in MARKERS for t in COSTAS])


def spectrum(audio, lead: int):
    """The transform of the whole slot, once for all the places."""
    padded = np.zeros(LENGTH)
    piece = audio[: LENGTH - lead]
    padded[lead : lead + len(piece)] = piece
    return np.fft.rfft(padded)


def bring_down(spec, frequency: float):
    """The band around a signal, shifted so that its lowest tone is at 0 Hz."""
    size = LENGTH // STEP
    first = int(round(frequency * LENGTH / FS))
    offsets = np.fft.fftfreq(size, 1 / size).astype(int)  # 0 upwards, then negative
    keep = (first + offsets >= 0) & (first + offsets < len(spec))
    out = np.zeros(size, complex)
    out[keep] = spec[first + offsets[keep]]
    return np.fft.ifft(out)


def align(base, start: int):
    """The frequency correction in Hz and first sample at which the markers are strongest."""
    starts = start + np.arange(-6, 7)
    index = starts[:, None, None] + PER_SYMBOL * _WHERE[None, :, None] + np.arange(PER_SYMBOL)
    blocks = base[np.clip(index, 0, len(base) - 1)]
    k = np.arange(PER_SYMBOL)
    best = (-1.0, 0.0, start)
    for df in np.arange(-2.0, 2.01, 0.5):
        wave = np.exp(-2j * np.pi * np.outer(_TONE / PER_SYMBOL + df / RATE, k))
        power = np.sum(np.abs(np.sum(blocks * wave, axis=2)) ** 2, axis=1)
        at = int(np.argmax(power))
        if power[at] > best[0]:
            best = (float(power[at]), float(df), int(starts[at]))
    return best[1], best[2]


def symbols(base, df: float, start: int):
    """The strength and phase of each of the eight tones in each of the 79 symbols."""
    index = start + np.arange(79 * PER_SYMBOL)
    y = np.where((index >= 0) & (index < len(base)), base[np.clip(index, 0, len(base) - 1)], 0)
    y = y * np.exp(-2j * np.pi * df / RATE * np.arange(len(y)))
    return np.fft.fft(y.reshape(79, PER_SYMBOL), axis=1)[:, :8]


# ANCHOR: together
def together(values, size: int):
    """Likelihoods of the 174 bits of many words, judging size data symbols at once.

    values is words x 79 symbols x 8 tones. The tones join without a jump in phase, so the
    correlations of neighbouring symbols can be added before their size is taken, as long as
    the channel holds still. Every run of tones is tried, and each bit goes by the strongest
    run that would make it a 1 against the strongest that would make it a 0.
    """
    data = values[:, DATA][:, :, GRAY]  # indexed by the three bits sent
    words = len(data)
    out = np.zeros((words, 58, 3))
    for half in (0, 29):
        for first in range(half, half + 29, size):
            run = min(size, half + 29 - first)
            total = data[:, first]
            for i in range(1, run):
                total = (total[:, :, None] + data[:, first + i, None, :]).reshape(words, -1)
            strength = np.abs(total)
            for bit in range(3 * run):
                best = strength.reshape(words, 1 << bit, 2, -1).max(axis=(1, 3))
                out[:, first + bit // 3, bit % 3] = best[:, 1] - best[:, 0]
    out = out.reshape(words, -1)
    spread = out.var(axis=1, keepdims=True)
    return out * np.sqrt(24 / np.where(spread > 0, spread, 1))


# ANCHOR_END: together


_GENERATOR = np.concatenate([np.eye(code.K, dtype=np.uint8), code.PARITY.astype(np.uint8)]).T


# ANCHOR: ordered
def ordered(likelihood, depth: int = 2):
    """Ordered-statistics decoding: the nearest word among those agreeing with the surest bits.

    91 bits that are independent and as trustworthy as possible fix a whole word. Try them as
    heard, then with any one and any two turned over, and keep the word that disagrees least
    with what was heard. Returns it and that disagreement, as a share of all the confidence.
    """
    order = np.argsort(-np.abs(likelihood))
    matrix = _GENERATOR[:, order].copy()
    pivots = []
    row = 0
    for column in range(code.N):
        found = np.flatnonzero(matrix[row:, column])
        if not len(found):
            continue
        other = row + found[0]
        if other != row:
            matrix[[row, other]] = matrix[[other, row]]
        clear = np.flatnonzero(matrix[:, column])
        matrix[clear[clear != row]] ^= matrix[row]
        pivots.append(column)
        row += 1
        if row == code.K:
            break
    heard = (likelihood[order] > 0).astype(np.uint8)
    sure = np.abs(likelihood[order])
    base = (heard[pivots] @ matrix) & 1
    wrong = base ^ heard
    tried = [wrong[None, :], wrong ^ matrix]
    if depth > 1:
        pairs = np.array(list(combinations(range(code.K), 2)))
        tried.append(wrong ^ matrix[pairs[:, 0]] ^ matrix[pairs[:, 1]])
    tried = np.concatenate(tried)
    cost = tried @ sure
    best = int(np.argmin(cost))
    word = np.empty(code.N, int)
    word[order] = tried[best] ^ heard
    return word, float(cost[best] / sure.sum())


# ANCHOR_END: ordered
