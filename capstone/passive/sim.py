"""A made-up transmitter, hills that reflect it, ships that move, and two receivers."""

from __future__ import annotations

import numpy as np

RATE = 256_000  # samples a second: an eighth of the recording's, to run in a browser


def scene(seconds: float, targets, rng, noise_db: float = -20.0, rate: int = RATE):
    """(reference, surveillance) samples.

    targets: (delay in samples, Doppler in Hz, echo against the direct signal in dB). noise_db:
    the surveillance receiver's noise against the direct signal.
    """
    count = int(seconds * rate)

    def noise(level_db):
        level = np.sqrt(10 ** (level_db / 10) / 2)
        return level * (rng.normal(size=count) + 1j * rng.normal(size=count))

    # A digital television signal looks like noise: many carriers, each with its own data.
    sent = noise(0)
    surveillance = sent.copy()  # the direct signal
    for delay, amplitude in ((3, 0.3), (9, 0.1), (17, 0.05)):  # hills and buildings
        surveillance[delay:] += amplitude * np.exp(2j * np.pi * rng.uniform()) * sent[:-delay]
    time = np.arange(count) / rate
    for delay, doppler, echo_db in targets:
        late = np.interp(time * rate - delay, np.arange(count), sent.real)
        late = late + 1j * np.interp(time * rate - delay, np.arange(count), sent.imag)
        surveillance += 10 ** (echo_db / 20) * late * np.exp(2j * np.pi * doppler * time)
    reference = sent + noise(-30)
    surveillance += noise(noise_db)
    return reference.astype(np.complex64), surveillance.astype(np.complex64)
