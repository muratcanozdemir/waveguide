"""Made-up ships around a made-up receiver, and what the receiver gets from them."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ais import message
from ais.radio import RATE, modulate, narrow

HERE = (39.16, -76.48)  # off Fort Smallwood, where the recording was made
NAMES = ("HERON", "KINGFISHER", "OSPREY", "CORMORANT", "PELICAN", "AVOCET", "GANNET", "PUFFIN")
SLOT = 256  # bits: the time is cut into slots of 26.7 ms, and a short message takes one


@dataclass(frozen=True)
class Ship:
    mmsi: int
    name: str
    latitude: float
    longitude: float
    speed: float  # knots
    course: float  # degrees


def fleet(count: int, rng) -> list[Ship]:
    ships = []
    for name in rng.permutation(NAMES)[:count]:
        north, east = rng.uniform(-0.09, 0.09), rng.uniform(-0.11, 0.11)
        ships.append(
            Ship(
                int(rng.integers(366_000_000, 369_000_000)),
                str(name),
                HERE[0] + north,
                HERE[1] + east,
                round(float(rng.uniform(0, 14)), 1),
                round(float(rng.uniform(0, 359)), 1),
            )
        )
    return ships


def listen(payloads, snr_db: float, rng, offset: float = 800.0):
    """One message in every other slot, as samples after the receiver's channel filter.

    snr_db: the signal against the noise inside that filter. offset: the largest error of a
    ship's carrier, Hz; each has its own.
    """
    slot = SLOT * RATE // 9600
    samples = np.zeros(slot * (2 * len(payloads) + 1), complex)
    for i, payload in enumerate(payloads):
        burst = modulate(message.frame(payload))[: slot - 40]
        turn = np.exp(2j * np.pi * rng.uniform(-offset, offset) / RATE * np.arange(len(burst)))
        at = 2 * i * slot + int(rng.integers(20, 40))
        samples[at : at + len(burst)] = burst * turn * np.exp(2j * np.pi * rng.uniform())
    noise = narrow(rng.normal(size=len(samples)) + 1j * rng.normal(size=len(samples)))
    noise *= np.sqrt(10 ** (-snr_db / 10) / np.mean(np.abs(noise) ** 2))
    return narrow(samples) + noise
