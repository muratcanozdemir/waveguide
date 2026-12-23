"""The signal at the antenna, made from where the satellites are and when they sent it.

Samples are complex baseband at 2.048 MHz, with noise of unit power.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from gps.acquisition import CHIP_RATE, CHIPS, ca_code
from stage11_digital_modulation.signals import complex_noise

from gpsfix.message import SUBFRAME_SECONDS, subframe
from gpsfix.orbits import LIGHT, ecef, look, satellite, seen_from

SAMPLE_RATE = 2.048e6
PER_MS = 2048
CARRIER = 1575.42e6  # L1
BIT_CHIPS = 20 * CHIPS  # 20 codes to a bit of the message
MASK = 10  # degrees: satellites lower than this are lost behind things
LEAD = 0.5  # seconds recorded before a subframe begins
DURATION = 2.4  # seconds recorded
IONOSPHERE = 5.0  # metres of extra path straight up, more when low


@dataclass(frozen=True)
class Seen:
    prn: int
    elevation: float  # degrees
    azimuth: float
    cn0: float  # dB-Hz


def visible(latitude: float, longitude: float, time: float, cn0: float):
    """The satellites above the mask, highest first. Low ones arrive weaker."""
    seen = []
    for prn in range(1, 25):
        elevation, azimuth = look(satellite(prn, time), latitude, longitude)
        if elevation > MASK:
            strength = cn0 + 4 * (np.sin(np.radians(elevation)) - 0.6)
            seen.append(Seen(prn, elevation, azimuth, float(strength)))
    return sorted(seen, key=lambda s: -s.elevation)


# ANCHOR: flight
def flight_time(prn: int, receiver, times, ionosphere: float = 0.0):
    """Seconds from sending to arrival at the given times, the delay of the air included."""
    delay = np.full(len(times), 0.075)
    for _ in range(3):  # where it was when it sent depends on how long ago that was
        position = seen_from(satellite(prn, times - delay), receiver)
        delay = np.linalg.norm(position - receiver, axis=-1) / LIGHT
    if ionosphere:
        towards = position - receiver
        up = receiver / np.linalg.norm(receiver)
        sine = towards @ up / np.linalg.norm(towards, axis=-1)
        delay = delay + ionosphere / np.maximum(sine, 0.1) / LIGHT
    return delay


# ANCHOR_END: flight


def record(latitude: float, longitude: float, time: float, sky, rng, ionosphere: float = 0.0):
    """DURATION seconds from a recorder switched on just before a subframe.

    time is the start of that subframe, a multiple of 6 s. Returns the samples and the true
    position of the antenna.
    """
    receiver = ecef(latitude, longitude, 100.0)
    count = int(DURATION * SAMPLE_RATE)
    start = time - LEAD + 0.075  # the subframe's beginning arrives about LEAD in
    samples = complex_noise(count, 1.0, rng).astype(np.complex64)
    # The bits: the end of one subframe, then the next, then whatever follows.
    before = rng.integers(0, 2, 100)
    words = subframe(int(time) // SUBFRAME_SECONDS + 1)
    after = rng.integers(0, 2, 200)
    bits = 1 - 2 * np.concatenate([before, words, after])

    ticks = start + np.linspace(0, DURATION, 25)
    for s in sky:
        # The flight time changes smoothly: work it out every 100 ms and interpolate.
        delays = flight_time(s.prn, receiver, ticks, ionosphere)
        amplitude = np.sqrt(10 ** (s.cn0 / 10) / SAMPLE_RATE)
        code = (1 - 2 * ca_code(s.prn)).astype(np.float32)
        phase = rng.uniform(0, 2 * np.pi)
        for first in range(0, count, 200 * PER_MS):
            n = np.arange(first, min(first + 200 * PER_MS, count))
            t = start + n / SAMPLE_RATE
            delay = np.interp(t, ticks, delays)
            # Chips since the start of the subframe, by the satellite's clock.
            chips = (n / SAMPLE_RATE - LEAD + 0.075 - delay) * CHIP_RATE
            whole = np.floor(chips).astype(np.int64)
            data = bits[np.floor_divide(whole, BIT_CHIPS) + len(before)]
            turn = phase - 2 * np.pi * np.mod(CARRIER * delay, 1.0)
            samples[n] += amplitude * code[whole % CHIPS] * data * np.exp(1j * turn)
    return samples, receiver
