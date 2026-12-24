"""A made-up slot on the band: several stations at once, in noise."""

from __future__ import annotations

import numpy as np

from ft8.code import encode
from ft8.message import pack
from ft8.radio import FS, SLOT, tones, waveform

# Calls from the block that is never issued to anyone, Q.
CALLS = ("Q1ABC", "Q2XYZ", "Q3DEF", "Q4GHI", "Q5JKL", "Q6MNO", "Q7PQR", "Q8STU", "Q9VW", "Q0ZZ")
GRIDS = ("JO21", "KN41", "FN42", "PM95", "IO91", "JN70", "GG66", "QF56")


def noise_power(snr_db: float) -> float:
    """The variance of noise, sample by sample, that puts a unit tone at snr_db in 2500 Hz."""
    return 0.5 / 10 ** (snr_db / 10) * (FS / 2) / 2500


def message(rng) -> str:
    mine, yours = rng.choice(CALLS, 2, replace=False)
    kind = rng.integers(3)
    if kind == 0:
        return f"CQ {mine} {rng.choice(GRIDS)}"
    if kind == 1:
        return f"{yours} {mine} -{rng.integers(1, 20):02d}"
    return f"{yours} {mine} {rng.choice(['RR73', '73', 'RRR'])}"


def slot(stations, snr_db: float, rng):
    """stations are (text, frequency, offset, level_db above the weakest)."""
    audio = rng.standard_normal(SLOT) * np.sqrt(noise_power(snr_db))
    for text, frequency, offset, level in stations:
        wave = waveform(tones(encode(pack(text))), frequency) * 10 ** (level / 20)
        start = int(round((0.5 + offset) * FS))
        audio[start : start + len(wave)] += wave
    return audio
