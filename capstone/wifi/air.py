"""What lies between a made-up access point and the receiver."""

from __future__ import annotations

import numpy as np

from wifi import phy


def through(frames, snr_db: float, rng, echo: float = 0.0, offset: float = 0.0, gap: int = 200):
    """The frames one after another, with echoes, a frequency offset and noise.

    echo: the strength of the reflections, against the direct path. They arrive within 400 ns,
    well inside the cyclic prefix, each with its own phase, and fade from frame to frame.
    """
    pieces = [np.zeros(gap, complex)]
    for frame in frames:
        delays = 8
        taps = (rng.normal(size=delays) + 1j * rng.normal(size=delays)) / np.sqrt(2)
        taps *= echo * np.exp(-np.arange(delays) / 3)
        taps[0] = 1
        taps /= np.linalg.norm(taps)
        pieces += [np.convolve(frame, taps), np.zeros(gap, complex)]
    samples = np.concatenate(pieces)
    samples *= np.exp(2j * np.pi * offset / phy.SAMPLE_RATE * np.arange(len(samples)))
    level = np.sqrt(10 ** (-snr_db / 10) / 2)
    return samples + level * (rng.normal(size=len(samples)) + 1j * rng.normal(size=len(samples)))
