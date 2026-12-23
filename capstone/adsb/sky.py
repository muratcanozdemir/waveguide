"""Made-up aircraft around a made-up receiver, and what they broadcast."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from adsb.message import identification, position, velocity
from adsb.radio import LENGTH, SAMPLE_RATE, on_air

HERE = (52.3, 4.3)  # latitude and longitude of the receiver
REACH = 1.0  # degrees of latitude to each side that aircraft are placed within
_WIDTH = REACH / np.cos(np.radians(HERE[0]))  # the same distance in longitude


@dataclass(frozen=True)
class Aircraft:
    address: int
    callsign: str
    latitude: float
    longitude: float
    altitude: int  # feet
    speed: float  # knots
    track: float  # degrees from north
    climb: int  # feet a minute

    def messages(self):
        """Its name, an even and an odd position, and its velocity."""
        where = (self.address, self.latitude, self.longitude, self.altitude)
        return [
            identification(self.address, self.callsign),
            position(*where, 0),
            position(*where, 1),
            velocity(self.address, self.speed, self.track, self.climb),
        ]


def fleet(count: int, rng):
    return [
        Aircraft(
            int(rng.integers(1, 1 << 24)),
            f"WG{100 + k}",
            float(HERE[0] + rng.uniform(-REACH, REACH)),
            float(HERE[1] + rng.uniform(-_WIDTH, _WIDTH)),
            int(rng.integers(40, 1600)) * 25,
            float(rng.uniform(150, 500)),
            float(rng.uniform(0, 360)),
            int(rng.integers(-30, 31)) * 64,
        )
        for k in range(count)
    ]


def listen(aircraft, milliseconds: float, snr_db: float, rng):
    """Every aircraft's messages, each at a random moment of the time listened.

    Returns the samples and the messages sent, as (bits, start) in the order sent. Messages
    that happen to overlap are added together, as on the air.
    """
    samples = int(milliseconds * SAMPLE_RATE / 1000)
    sent = [bits for a in aircraft for bits in a.messages()]
    starts = rng.uniform(0, samples - LENGTH - 1, len(sent))
    messages = sorted(zip(sent, starts.tolist(), strict=True), key=lambda m: m[1])
    return on_air(messages, samples, snr_db, rng), messages
