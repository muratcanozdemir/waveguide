"""The radar, the things in front of it and the samples it takes of their echoes.

The samples are what is left after each echo is mixed with the chirp being sent: one complex
tone per target. They are scaled so that the noise has unit power.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from stage11_digital_modulation.signals import complex_noise

LIGHT = 299_792_458.0
CARRIER = 77e9  # Hz, the band of car radars
WAVELENGTH = LIGHT / CARRIER
BANDWIDTH = 300e6  # Hz swept by one chirp
SWEEP = 40e-6  # seconds a chirp lasts
PERIOD = 50e-6  # seconds from the start of one chirp to the next
SAMPLES = 256  # per chirp
CHIRPS = 128  # per frame
ANTENNAS = 8  # receiving, half a wavelength apart
SLOPE = BANDWIDTH / SWEEP  # Hz per second
SAMPLE_RATE = SAMPLES / SWEEP

RANGE_CELL = LIGHT / (2 * BANDWIDTH)  # metres
REACH = SAMPLES * RANGE_CELL  # metres, the farthest that does not fold back
TOP_SPEED = WAVELENGTH / (4 * PERIOD)  # m/s either way before the speed wraps round


@dataclass(frozen=True)
class Target:
    distance: float  # metres
    speed: float  # m/s, positive going away
    angle: float  # degrees, positive to the right
    size: float = 10.0  # radar cross-section, square metres: a car is about 10


def snr_db(target: Target, reference_db: float) -> float:
    """Echo power over noise in one sample.

    reference_db is that of a 10 square metre target at 10 m. The power falls as the fourth
    power of the distance: the wave spreads on the way there and again on the way back.
    """
    return reference_db + 10 * np.log10(target.size / 10) - 40 * np.log10(target.distance / 10)


# ANCHOR: echo
def echoes(targets, reference_db: float, rng, chirps: int = CHIRPS):
    """One frame of samples, antennas x chirps x samples."""
    fast = np.arange(SAMPLES) / SAMPLE_RATE
    slow = np.arange(chirps)
    frame = complex_noise(ANTENNAS * chirps * SAMPLES, 1.0, rng).reshape(ANTENNAS, chirps, SAMPLES)
    for target in targets:
        # The echo left a round trip ago, when the sweep was lower by slope x delay.
        doppler = 2 * target.speed / WAVELENGTH
        beat = SLOPE * 2 * target.distance / LIGHT + doppler
        # A wave from one side reaches each antenna a little later than the one before.
        step = 0.5 * np.sin(np.radians(target.angle))
        tone = np.exp(2j * np.pi * beat * fast)
        turn = np.exp(2j * np.pi * (doppler * PERIOD * slow + rng.uniform()))
        across = np.exp(2j * np.pi * step * np.arange(ANTENNAS))
        amplitude = 10 ** (snr_db(target, reference_db) / 20)
        frame += amplitude * across[:, None, None] * turn[:, None] * tone
    return frame


# ANCHOR_END: echo
