"""Find every station in a slot of audio and read it.

Search for the Costas arrays, measure the eight tones of each symbol, turn their strengths
into likelihoods for the decoder, and take what has been read out of the audio so that
whatever it covered can be read too.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from weaksignal import code
from weaksignal.message import (
    COSTAS,
    DATA_AT,
    GRAY,
    MESSAGE_BITS,
    SYMBOLS,
    SYNC_AT,
    check,
    tones,
    unpack,
)
from weaksignal.radio import RATE, REFERENCE, SPACING, SYMBOL, modulate

LOW, HIGH = 200.0, 2600.0  # Hz searched for the lowest tone
HOP = SYMBOL // 4
BINS = 2 * SYMBOL  # of each transform: two to a tone
CANDIDATES = 40
THRESHOLD = 1.6  # sync tones this many times as strong as the rest
PASSES = 3
# The samples of the sync symbols and their tones.
SYNC = [(start + i, tone) for start in SYNC_AT for i, tone in enumerate(COSTAS)]


def waterfall(audio):
    """Power against time and frequency: one row each quarter symbol, two bins to a tone."""
    starts = range(0, len(audio) - SYMBOL + 1, HOP)
    frames = np.stack([audio[s : s + SYMBOL] for s in starts])
    return np.abs(np.fft.rfft(frames, BINS, axis=1)) ** 2


# ANCHOR: search
def search(audio):
    """Places where the Costas arrays show: (score, first sample, frequency), best first."""
    power = waterfall(audio)
    low, high = int(LOW / SPACING * 2), int(HIGH / SPACING * 2)
    offsets = len(power) - 4 * (SYMBOLS - 1)  # starts at which the whole message fits
    hit = np.zeros((offsets, high - low))
    every = np.zeros_like(hit)
    for symbol, tone in SYNC:
        rows = power[4 * symbol : 4 * symbol + offsets]
        hit += rows[:, low + 2 * tone : high + 2 * tone]
        for other in range(8):
            every += rows[:, low + 2 * other : high + 2 * other]
    score = hit / ((every - hit) / 7)

    found = []
    remaining = score.copy()
    while len(found) < CANDIDATES:
        t, f = np.unravel_index(np.argmax(remaining), remaining.shape)
        if remaining[t, f] < THRESHOLD:
            break
        found.append((float(score[t, f]), int(t) * HOP, (low + int(f)) * SPACING / 2))
        # One station makes one candidate: blank what is within a tone and half a symbol.
        remaining[max(t - 2, 0) : t + 3, max(f - 2, 0) : f + 3] = 0
    return found


# ANCHOR_END: search


@lru_cache(maxsize=64)
def _waves(frequency: float):
    """The 8 tones above this frequency, as columns. The search asks for the same ones often."""
    t = np.arange(SYMBOL) / RATE
    return np.exp(-2j * np.pi * np.outer(t, frequency + SPACING * np.arange(8)))


def measure(audio, first: int, frequency: float, symbols=range(SYMBOLS)):
    """The complex strength of each of the 8 tones in each symbol, symbols x tones."""
    padded = np.pad(audio, (SYMBOL, SYMBOL))
    frames = np.stack([padded[SYMBOL + first + SYMBOL * s :][:SYMBOL] for s in symbols])
    return frames @ _waves(float(frequency))


def refine(audio, first: int, frequency: float):
    """Move the start and frequency to where the sync tones are strongest."""
    symbols = [s for s, _ in SYNC]
    wanted = [tone for _, tone in SYNC]

    def strength(first, frequency):
        got = measure(audio, first, frequency, symbols)
        return np.sum(np.abs(got[np.arange(len(wanted)), wanted]) ** 2)

    for time_step, frequency_step in ((160, 0.8), (60, 0.4), (30, 0.2)):
        first = max((first + d * time_step for d in (-1, 0, 1)), key=lambda x: strength(x, frequency))
        frequency = max(
            (frequency + d * frequency_step for d in (-1, 0, 1)), key=lambda x: strength(first, x)
        )
    return first, frequency


# ANCHOR: soft
def likelihoods(strengths):
    """A likelihood for each of the 174 bits, from the sizes of the tones.

    The phase of each tone is unknown, so only its size counts. A bit is as likely a 1 as the
    loudest tone that would make it one is louder than the loudest that would make it zero.
    """
    size = np.abs(strengths[list(DATA_AT)])[:, list(GRAY)]  # symbols x the 3 bits' value
    values = np.arange(8)
    ratios = np.stack(
        [size[:, values & bit > 0].max(axis=1) - size[:, values & bit == 0].max(axis=1) for bit in (4, 2, 1)],
        axis=1,
    ).ravel()
    return ratios * (2.8 / np.std(ratios))


# ANCHOR_END: soft


@dataclass(frozen=True)
class Heard:
    text: str
    frequency: float  # Hz
    start: float  # seconds
    snr_db: float
    pass_number: int


def read(audio, first: int, frequency: float):
    """The text at this place, or None."""
    word = code.decode(likelihoods(measure(audio, first, frequency)))
    if word is None or not word.any():
        return None
    message, sent_check = word[:MESSAGE_BITS], word[MESSAGE_BITS : code.K]
    if not np.array_equal(check(message), sent_check):
        return None
    return unpack(message)


# ANCHOR: subtract
def subtract(audio, text: str, first: int, frequency: float):
    """Take a decoded station out of the audio, and say how strong it was.

    What was sent is now known exactly, all but its amplitude and phase. Mixing the audio
    with it and averaging over a symbol gives both, as they drift.
    """
    wave = modulate(tones(text), frequency)
    begin, end = max(first, 0), min(first + len(wave), len(audio))
    wave = wave[begin - first : end - first]
    mixed = audio[begin:end] * wave.conj()
    window = np.ones(SYMBOL)
    size = len(mixed) + SYMBOL

    def running(x):
        """The sum over the symbol about each sample."""
        summed = np.fft.ifft(np.fft.fft(x, size) * np.fft.fft(window, size))
        return summed[SYMBOL // 2 : SYMBOL // 2 + len(x)]

    average = running(mixed) / running(np.ones(len(mixed))).real
    model = 2 * np.real(average * wave)
    out = audio.copy()
    out[begin:end] -= model
    return out, float(np.mean(model**2))


# ANCHOR_END: subtract


def receive(audio, passes: int = PASSES):
    """Every station that can be read, strongest search result first."""
    heard = []
    audio = np.asarray(audio, dtype=float)
    for number in range(1, passes + 1):
        new = 0
        for _, first, frequency in search(audio):
            first, frequency = refine(audio, first, frequency)
            text = read(audio, first, frequency)
            if text is None or any(h.text == text for h in heard):
                continue
            audio, power = subtract(audio, text, first, frequency)
            # The noise, from the middle of the spectrum's powers, brought to 2500 Hz.
            noise = np.median(np.abs(np.fft.rfft(audio)) ** 2) / np.log(2) / len(audio)
            snr = 10 * np.log10(power / (noise * REFERENCE / (RATE / 2)))
            heard.append(Heard(text, float(frequency), first / RATE, float(snr), number))
            new += 1
        if not new:
            break
    return heard
