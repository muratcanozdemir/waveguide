"""The path from a made-up satellite: noise, a carrier off frequency and clocks that disagree."""

from __future__ import annotations

import numpy as np


def through(samples, rate: float, snr_db: float, rng, offset: float = 0.0, clock_ppm: float = 0.0):
    """samples as a receiver records them.

    snr_db: the carrier against the noise across the whole recorded band. offset: Hz that the
    receiver is off tune by. clock_ppm: how much faster the receiver's clock counts than the
    sender's, in millionths.
    """
    if clock_ppm:
        at = np.arange(int(len(samples) * (1 + clock_ppm * 1e-6))) / (1 + clock_ppm * 1e-6)
        index = np.arange(len(samples))
        samples = np.interp(at, index, samples.real) + 1j * np.interp(at, index, samples.imag)
    turned = samples * np.exp(2j * np.pi * offset / rate * np.arange(len(samples)))
    level = np.sqrt(10 ** (-snr_db / 10) / 2)
    noise = rng.normal(size=len(samples)) + 1j * rng.normal(size=len(samples))
    return (turned + level * noise).astype(np.complex64)
