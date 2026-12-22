"""Error rates of the antenna arrangements over fading multipath channels."""

from __future__ import annotations

import numpy as np
from channel import awgn, exponential_profile, rayleigh_taps

from mimo.modem import Config, N, receive, transmit

MULTIPATH = exponential_profile(8, 2.0)


def n0_for(ebn0_db: float, config: Config) -> float:
    """Noise power for an Eb/N0 counting all the bits sent together in one symbol time."""
    rate = 0.5 if config.coded else 1.0
    return 1 / (rate * config.bits_per_symbol * config.streams * 10 ** (ebn0_db / 10))


# ANCHOR: through
def through(sent, taps, n0: float, rng):
    """Each receive antenna hears every transmit antenna over its own paths, plus noise.

    taps is (rx x tx x delays).
    """
    heard = [sum(np.convolve(x, h) for x, h in zip(sent, row, strict=True)) for row in taps]
    return np.stack([awgn(y, n0, rng) for y in heard])


# ANCHOR_END: through


def error_rates(
    config: Config,
    ebn0_db: float,
    rng,
    frames: int = 100,
    n_bits: int = 960,
    genie: bool = False,
) -> tuple[float, float]:
    """(bit error rate, fraction of frames with any error), each frame on a fresh channel.

    genie gives the receiver the true channel and noise power.
    """
    n0 = n0_for(ebn0_db, config)
    wrong = lost = 0
    for _ in range(frames):
        bits = rng.integers(0, 2, n_bits)
        taps = np.array([[rayleigh_taps(MULTIPATH, rng) for _ in range(config.tx)] for _ in range(config.rx)])
        heard = through(transmit(bits, config), taps, n0, rng)
        known = {}
        if genie:
            known = dict(channel=np.moveaxis(np.fft.fft(taps, N), 2, 0), noise=n0)
        errors = int(np.sum(receive(heard, n_bits, config, **known).bits != bits))
        wrong += errors
        lost += errors > 0
    return wrong / (frames * n_bits), lost / frames
