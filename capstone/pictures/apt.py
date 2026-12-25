"""Automatic Picture Transmission: the analogue weather pictures of the NOAA satellites.

Two lines a second, each 2080 words: for each of two cameras' channels a sync pulse, a space, the
picture and a strip of grey steps. A word's brightness is the strength of a 2400 Hz tone, which
frequency-modulates the radio carrier.
"""

from __future__ import annotations

import numpy as np

from pictures import radio

WORDS = 2080  # in a line
WORD_RATE = 4160
TONE = 2400
DEVIATION = 17_000  # Hz
OVER = 4  # samples a word, while the lines are being found
PICTURE = 909  # words of picture in each half
FIRST = (86, 86 + WORDS // 2)  # where the picture begins in each half
# Seven cycles at 1040 Hz open the first half, and seven pulses at 832 Hz the second.
SYNC_A = np.array([0] * 4 + [1, 1, 0, 0] * 7 + [0] * 7, float)
SYNC_B = np.array([0] * 4 + [1, 1, 1, 0, 0] * 7, float)


def modulate(picture, rate: int = 50_000):
    """A picture 909 wide, grey 0 to 1, in both halves, as radio samples."""
    picture = np.clip(picture, 0, 1)
    words = np.zeros((len(picture), WORDS))
    for half, (sync, start) in enumerate(zip((SYNC_A, SYNC_B), FIRST, strict=True)):
        words[:, half * WORDS // 2 : half * WORDS // 2 + len(sync)] = sync
        words[:, start : start + PICTURE] = picture
    count = len(picture) * rate // 2
    t = np.arange(count) / rate
    level = 0.05 + 0.82 * words.ravel()[(t * WORD_RATE).astype(int)]
    return radio.fm_modulate(level * np.sin(2 * np.pi * TONE * t), rate, DEVIATION)


# ANCHOR: envelope
def brightness(frequency, rate: float):
    """The strength of the 2400 Hz tone, OVER times a word.

    Multiplying by a turning phasor brings the tone to zero frequency, where a low-pass keeps
    it and nothing else; its size is the brightness. A carrier off frequency, as Doppler makes
    it, only adds a constant before this step, which the low-pass removes.
    """
    turning = np.exp(-2j * np.pi * TONE / rate * np.arange(len(frequency))).astype(np.complex64)
    strength = np.abs(radio.filtered(frequency * turning, radio.lowpass(2100, rate, 61)))
    times = np.arange(int(len(frequency) / rate * WORD_RATE * OVER)) / (WORD_RATE * OVER)
    return np.interp(times, np.arange(len(strength)) / rate, strength).astype(np.float32)


# ANCHOR_END: envelope


def _score(level):
    """How much each place looks like sync A: its correlation, from -1 to 1."""
    template = np.repeat(SYNC_A, OVER)
    template = (template - template.mean()) / np.linalg.norm(template - template.mean())
    size = len(template)
    total = np.concatenate([[0], np.cumsum(level, dtype=float)])
    square = np.concatenate([[0], np.cumsum(level.astype(float) ** 2)])
    mean = (total[size:] - total[:-size]) / size
    spread = np.sqrt(np.maximum(square[size:] - square[:-size] - size * mean**2, 1e-9))
    return np.correlate(level, template.astype(np.float32), mode="valid") / spread


def decode(samples, rate: float, step: int = 1):
    """The lines of a recording as a grey picture 2080 wide, and how sure each line's sync is.

    step: keep every step-th sample before demodulating.
    """
    if len(samples) < rate:  # two lines take a second, and fewer give no pace
        return np.zeros((0, WORDS), np.uint8), np.zeros(0)
    frequency = radio.fm_demodulate(samples, rate, 21_000, step)
    level = brightness(frequency, rate / step)
    score = _score(level)
    line = WORDS * OVER
    count = (len(score) - 1) // line
    if count < 2:
        return np.zeros((0, WORDS), np.uint8), np.zeros(0)
    first, pace = radio.rhythm(score, line)
    starts = radio.fit_lines(score, pace, count, first, bend=30)
    starts = starts[(starts >= 0) & (starts + line <= len(level))]
    places = (starts[:, None] + np.arange(WORDS) * OVER + (OVER - 1) / 2).ravel()
    words = np.interp(places, np.arange(len(level)), level).reshape(-1, WORDS)
    words = (words + np.roll(words, 1, axis=1)) / 2  # half a word of smoothing
    low, high = np.percentile(words, (1, 99))
    picture = np.clip((words - low) / max(high - low, 1e-9) * 255, 0, 255).astype(np.uint8)
    sure = score[np.clip(np.round(starts).astype(int), 0, len(score) - 1)]
    return picture, sure
