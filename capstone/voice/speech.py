"""Something to say: a made-up voice, so that no recording is needed.

A voice is a source and a filter. The source is the pulses of the vocal folds, or the hiss of
air for sounds such as "s"; the filter is the mouth and throat, whose resonances, the
formants, say which sound it is.
"""

from __future__ import annotations

import numpy as np

FS = 8000  # samples a second, as on the telephone

# The first three formants of some vowels, Hz.
VOWELS = {
    "a": (730, 1090, 2440),
    "i": (270, 2290, 3010),
    "u": (300, 870, 2240),
    "e": (530, 1840, 2480),
    "o": (570, 840, 2410),
}
# Syllables as (hiss before, vowel from, vowel to), "" for no hiss.
PHRASE = (
    ("s", "a", "i"),
    ("", "e", "o"),
    ("s", "i", "u"),
    ("", "o", "a"),
    ("", "u", "e"),
    ("s", "o", "i"),
    ("", "a", "u"),
)


def _resonate(x, frequencies, bandwidth: float = 90.0):
    """Pass x through a two-pole resonator whose frequency may change from sample to sample."""
    radius = np.exp(-np.pi * bandwidth / FS)
    first = 2 * radius * np.cos(2 * np.pi * np.asarray(frequencies) / FS)
    out = np.zeros(len(x))
    one = two = 0.0
    for i, (sample, a) in enumerate(zip(x.tolist(), first.tolist(), strict=True)):
        one, two = sample * (1 - radius) + a * one - radius**2 * two, one
        out[i] = one
    return out


def speech(seconds: float = 3.0, pitch: float = 120.0, seed: int = 0):
    """A phrase of syllables with pauses, scaled to a peak of 0.5."""
    rng = np.random.default_rng(seed)
    syllable = int(0.32 * FS)
    pieces, phase = [], 0.0
    for k in range(int(np.ceil(seconds * FS / syllable))):
        hiss, start, end = PHRASE[k % len(PHRASE)]
        piece = np.zeros(syllable)
        voiced = np.arange(int(0.07 * FS), int(0.27 * FS))
        n = len(voiced)
        # The pitch falls a little through each syllable.
        f0 = pitch * np.linspace(1.12, 0.9, n) * (1 + 0.08 * np.sin(2 * np.pi * k / 5))
        turns = phase + np.cumsum(f0) / FS
        phase = turns[-1] % 1
        pulses = np.diff(np.floor(turns), prepend=np.floor(turns[0])) * (FS / f0)
        source = np.zeros(n)
        previous = 0.0
        for i, p in enumerate(pulses.tolist()):
            previous = p + 0.9 * previous  # a pulse of air is not a spike
            source[i] = previous
        source = np.diff(source, prepend=0.0)  # the lips send changes of flow
        sound = sum(
            gain * _resonate(source, np.linspace(VOWELS[start][j], VOWELS[end][j], n), 70 + 30 * j)
            for j, gain in enumerate((1.0, 0.7, 0.4))
        )
        fade = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (0.02 * FS))
        piece[voiced] = sound * fade / np.max(np.abs(sound))
        if hiss:
            noise = np.diff(rng.standard_normal(int(0.07 * FS) + 1))
            noise = _resonate(noise, np.full(len(noise), 3300.0), 900)
            piece[: len(noise)] = 0.25 * noise * np.hanning(len(noise)) / np.max(np.abs(noise))
        pieces.append(piece)
    out = np.concatenate(pieces)[: int(seconds * FS)]
    return 0.5 * out / np.max(np.abs(out))
