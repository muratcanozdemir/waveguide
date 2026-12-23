"""What a row of antennas half a wavelength apart receives.

Angles are in degrees from straight ahead, positive to the right. A snapshot is one sample
from every antenna at once, and the noise in it has unit power on each.
"""

from __future__ import annotations

import numpy as np
from stage11_digital_modulation.signals import complex_noise


# ANCHOR: steering
def steering(angles, antennas: int):
    """The phases a wave from each angle puts on the antennas, antennas x angles.

    It reaches each antenna pi sin(angle) later in phase than the one to its left.
    """
    step = np.pi * np.sin(np.radians(np.atleast_1d(angles)))
    return np.exp(1j * np.outer(np.arange(antennas), step))


# ANCHOR_END: steering


def receive(
    angles,
    snr_db: float,
    antennas: int,
    snapshots: int,
    rng,
    coherent: bool = False,
    phase_error: float = 0.0,
):
    """Snapshots, antennas x snapshots, of one transmitter at each angle, all equally strong.

    coherent transmitters send the same signal, as a wave and its reflection do. phase_error
    is the standard deviation in degrees of each antenna's uncalibrated phase.
    """
    count = len(np.atleast_1d(angles))
    amplitude = 10 ** (snr_db / 20)
    if coherent:
        one = complex_noise(snapshots, 1.0, rng)
        turns = np.exp(2j * np.pi * rng.uniform(size=count))
        sent = turns[:, None] * one
    else:
        sent = complex_noise(count * snapshots, 1.0, rng).reshape(count, snapshots)
    errors = np.exp(1j * np.radians(phase_error) * rng.standard_normal(antennas))
    noise = complex_noise(antennas * snapshots, 1.0, rng).reshape(antennas, snapshots)
    return errors[:, None] * (steering(angles, antennas) @ (amplitude * sent)) + noise
