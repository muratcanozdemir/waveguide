"""A circular orbit seen from a point on the ground: distance, height in the sky and Doppler.

The Earth's own turning is left out, so a pass is a great circle that misses the station by
some angle. Time is in seconds from the closest approach.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np

EARTH = 6371e3  # radius, m
MU = 3.986004418e14  # the Earth's gravitational parameter, m^3/s^2
LIGHT = 299_792_458.0
MASK_DEG = 10.0  # below this the satellite is behind trees and roofs


@dataclass(frozen=True)
class Pass:
    altitude: float = 550e3  # m
    highest_deg: float = 80.0  # elevation at the middle of the pass

    @cached_property
    def radius(self) -> float:
        return EARTH + self.altitude

    @cached_property
    def turn(self) -> float:
        """Radians a second round the orbit."""
        return float(np.sqrt(MU / self.radius**3))

    @cached_property
    def miss(self) -> float:
        """The angle at the Earth's centre between station and orbit, from the highest elevation."""
        up = np.radians(self.highest_deg)
        return float(np.arccos(EARTH / self.radius * np.cos(up)) - up)

    # ANCHOR: geometry
    def distance(self, t):
        """To the satellite: the cosine rule in the triangle of station, centre and satellite."""
        between = np.cos(self.miss) * np.cos(self.turn * np.asarray(t, float))
        return np.sqrt(EARTH**2 + self.radius**2 - 2 * EARTH * self.radius * between)

    def elevation_deg(self, t):
        between = np.cos(self.miss) * np.cos(self.turn * np.asarray(t, float))
        return np.degrees(np.arcsin((self.radius * between - EARTH) / self.distance(t)))

    def doppler(self, t, carrier_hz: float):
        """The shift of the carrier: the rate at which the distance closes, over light's speed."""
        t = np.asarray(t, float)
        rate = EARTH * self.radius * np.cos(self.miss) * np.sin(self.turn * t) * self.turn
        return -carrier_hz * rate / self.distance(t) / LIGHT

    # ANCHOR_END: geometry

    @cached_property
    def half(self) -> float:
        """Seconds from the middle of the pass until the satellite sinks to the mask."""
        low, high = 0.0, np.pi / self.turn
        for _ in range(60):
            middle = (low + high) / 2
            low, high = (middle, high) if self.elevation_deg(middle) > MASK_DEG else (low, middle)
        return low
