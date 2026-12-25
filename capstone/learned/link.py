"""The link the receivers are compared on: 16-QAM through things that may go wrong."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from stage11_digital_modulation.signals import constellation

POINTS = constellation("qam", 16)
BITS = 4


@dataclass(frozen=True)
class Link:
    snr_db: float = 20.0
    echoes: tuple[complex, ...] = (1,)  # the channel's taps, one a symbol
    drive: float = 0.0  # how hard the amplifier is pushed, 0 (linear) to 1 (well into saturation)
    wander: float = 0.0  # how far the phase strays, radians rms, after a carrier loop has done what it can


MEMORY = 0.98  # of the phase from one symbol to the next
ECHOES = (1, 0.35 * np.exp(2.1j), 0.2 * np.exp(-0.9j))


# ANCHOR: amplifier
def amplify(x, drive: float):
    """A power amplifier near its limit: large samples are squashed and turned.

    drive sets how near the limit the constellation's corners come. The squashing is Rapp's
    model and the turning grows with the power, as in travelling-wave tubes.
    """
    if not drive:
        return x
    size = np.abs(x)
    limit = 2.0 - 0.8 * drive  # in units of the signal's root mean square
    squashed = x / (1 + (size / limit) ** 4) ** 0.25
    return squashed * np.exp(0.9j * drive * size**2 / (1 + size**2))


# ANCHOR_END: amplifier


def send(count: int, link: Link, rng):
    """(labels, received samples): count random symbols through the link."""
    labels = rng.integers(0, len(POINTS), count)
    x = amplify(POINTS[labels], link.drive)
    y = np.convolve(x, np.asarray(link.echoes, complex))[:count]
    if link.wander:
        steps = rng.normal(0, link.wander * np.sqrt(1 - MEMORY**2), count)
        phase = np.empty(count)
        last = rng.normal(0, link.wander)
        for i, step in enumerate(steps):
            phase[i] = last = MEMORY * last + step
        y = y * np.exp(1j * phase)
    n0 = np.mean(np.abs(y) ** 2) * 10 ** (-link.snr_db / 10)
    return labels, y + np.sqrt(n0 / 2) * (rng.normal(size=count) + 1j * rng.normal(size=count))


def bits_of(labels):
    return (labels[:, None] >> np.arange(BITS)[::-1]) & 1


def windows(y, reach: int):
    """For each symbol, the received samples from reach before it to reach after."""
    padded = np.concatenate([np.zeros(reach, complex), y, np.zeros(reach, complex)])
    return np.lib.stride_tricks.sliding_window_view(padded, 2 * reach + 1)
