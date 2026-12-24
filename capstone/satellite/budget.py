"""The link budget of a downlink at 11.7 GHz to a small dish, in decibels."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from satellite.orbit import LIGHT, Pass

CARRIER = 11.7e9  # Hz
SYMBOL_RATE = 30e6
EIRP_DBW = 22.0  # the satellite's power times its antenna's gain
FIGURE_DB = 9.0  # the dish's gain over its noise temperature, G/T, dB/K
ZENITH_DB = 0.2  # lost in clear air straight up
BOLTZMANN_DB = -228.6


@dataclass(frozen=True)
class Rain:
    """A shower that crosses the path: its worst extra loss, when and for how long."""

    peak_db: float = 0.0
    middle: float = 60.0  # seconds after the closest approach
    width: float = 40.0

    def loss(self, t):
        return self.peak_db * np.exp(-(((np.asarray(t, float) - self.middle) / self.width) ** 2))


DRY = Rain()


# ANCHOR: budget
def terms(orbit: Pass, t, rain: Rain = DRY):
    """What is added and taken away on the way, each in dB."""
    up = np.radians(orbit.elevation_deg(t))
    return {
        "EIRP": EIRP_DBW,
        "path": -20 * np.log10(4 * np.pi * orbit.distance(t) * CARRIER / LIGHT),
        # Low in the sky the path through the air, and the rain, is longer.
        "air and rain": -(ZENITH_DB + rain.loss(t)) / np.sin(up),
        "G/T": FIGURE_DB,
        "Boltzmann": -BOLTZMANN_DB,
        "bandwidth": -10 * np.log10(SYMBOL_RATE),
    }


def snr_db(orbit: Pass, t, rain: Rain = DRY):
    """Es/N0: the energy of a symbol over the noise density."""
    return sum(terms(orbit, t, rain).values())


# ANCHOR_END: budget
