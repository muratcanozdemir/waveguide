"""Channel is the simulated path between a transmitter and a receiver, shared by the capstones.

Signals are complex baseband samples. Delays are whole samples and frequencies are in cycles
per sample, so nothing here depends on a sample rate.
"""

from __future__ import annotations

import numpy as np
from stage09_propagation.signals import fading_process
from stage11_digital_modulation.signals import complex_noise
from stage16_mimo_cellular.signals import complex_gaussian


def exponential_profile(taps: int, decay: float):
    """Mean power of each delay tap, falling as exp(-l / decay), with unit sum."""
    powers = np.exp(-np.arange(taps) / decay)
    return powers / powers.sum()


def rayleigh_taps(powers, rng):
    """One draw of a static channel: independent Rayleigh gains with the given mean powers."""
    powers = np.asarray(powers, dtype=float)
    return np.sqrt(powers) * complex_gaussian(len(powers), rng)


# ANCHOR: fading
def fading_multipath(x, powers, doppler: float, rng):
    """Pass x through taps that each fade on their own; doppler is in cycles per sample."""
    x = np.asarray(x, dtype=complex)
    t = np.arange(len(x) + len(powers) - 1)
    out = np.zeros(len(t), complex)
    for delay, power in enumerate(powers):
        gain = fading_process(t[delay : delay + len(x)], doppler, rng)
        out[delay : delay + len(x)] += np.sqrt(power) * gain * x
    return out


# ANCHOR_END: fading


def carrier_offset(x, cycles_per_sample: float):
    """The frequency error between the two oscillators: a steadily turning phase."""
    return x * np.exp(2j * np.pi * cycles_per_sample * np.arange(len(x)))


def awgn(x, n0: float, rng):
    """Add circular complex Gaussian noise of power n0 to every sample."""
    return x + complex_noise(len(x), n0, rng)
