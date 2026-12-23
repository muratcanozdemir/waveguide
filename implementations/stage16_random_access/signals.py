"""Stage 16 — sharing one medium by random access: ALOHA, carrier sense and Wi-Fi's backoff.

Time in the ALOHA and CSMA formulas is counted in frame times. G is the offered load, the mean
number of transmissions begun per frame time (repeats included), and S is the throughput, the
fraction of time the medium carries frames that arrive whole.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def aloha_throughput(load, slotted: bool = False):
    """S = G e^(-2G), or G e^(-G) when transmissions may only start at slot boundaries."""
    load = np.asarray(load, dtype=float)
    return load * np.exp(-(1 if slotted else 2) * load)


def csma_throughput(load, a: float, slotted: bool = False):
    """Non-persistent carrier sense: a station that finds the medium busy tries again later.

    a is the propagation delay in frame times: how long a transmission stays unheard.
    """
    load = np.asarray(load, dtype=float)
    if slotted:  # the slot lasts as long as the propagation delay
        return a * load * np.exp(-a * load) / (1 - np.exp(-a * load) + a)
    return load * np.exp(-a * load) / (load * (1 + 2 * a) + np.exp(-a * load))


def simulate_aloha(load: float, n_frames: int, rng, slotted: bool = False) -> float:
    """Measured throughput: frames of unit length begin at the times of a Poisson process."""
    starts = np.cumsum(rng.exponential(1 / load, n_frames))
    duration = starts[-1]
    if slotted:
        starts = np.ceil(starts)
    # A frame survives if neither neighbour begins less than one frame time away.
    gaps = np.diff(starts, prepend=-np.inf, append=np.inf)
    return float(np.sum((gaps[:-1] >= 1) & (gaps[1:] >= 1)) / duration)


# ANCHOR: dcf
@dataclass(frozen=True)
class Wifi:
    """Times in microseconds. The values are those of Bianchi's analysis (802.11 at 1 Mbit/s)."""

    payload: float = 8184
    header: float = 400  # MAC and physical headers
    ack: float = 240
    rts: float = 288
    cts: float = 240
    slot: float = 50
    sifs: float = 28
    difs: float = 128
    delay: float = 1  # propagation
    window: int = 32  # backoff slots to draw from, the first time
    stages: int = 5  # times the window may double

    def durations(self, rts_cts: bool = False):
        """How long the medium is taken by a success and by a collision."""
        frame = self.header + self.payload
        success = frame + self.sifs + self.ack + self.difs + 2 * self.delay
        if not rts_cts:
            return success, frame + self.difs + self.delay
        success += self.rts + self.cts + 2 * self.sifs + 2 * self.delay
        return success, self.rts + self.difs + self.delay


def attempt_probability(n: int, window: int = 32, stages: int = 5):
    """Bianchi's model of n stations that always have a frame to send.

    Returns (tau, p): the chance that a station transmits in a given slot, and the chance
    that a transmission collides. Each fixes the other, so solve for p by bisection.
    """

    def tau(p):
        doubling = sum((2 * p) ** i for i in range(stages))
        return 2 / (1 + window + p * window * doubling)

    low, high = 0.0, 1.0
    for _ in range(60):
        p = (low + high) / 2
        if 1 - (1 - tau(p)) ** (n - 1) > p:
            low = p
        else:
            high = p
    return tau(p), p


def dcf_throughput(n: int, wifi: Wifi = Wifi(), rts_cts: bool = False) -> float:
    """Fraction of time that carries payload, by Bianchi's formula."""
    tau, _ = attempt_probability(n, wifi.window, wifi.stages)
    busy = 1 - (1 - tau) ** n  # someone transmits in this slot
    alone = n * tau * (1 - tau) ** (n - 1)  # exactly one does
    success, collision = wifi.durations(rts_cts)
    mean_slot = (1 - busy) * wifi.slot + alone * success + (busy - alone) * collision
    return alone * wifi.payload / mean_slot


def simulate_dcf(n: int, rng, wifi: Wifi = Wifi(), rts_cts: bool = False, events: int = 20000):
    """Run the backoff itself. Returns (throughput, fraction of transmissions that collide).

    Each station counts down a random number of idle slots, freezing while the medium is
    busy, and transmits at zero. After a collision it doubles its window; after a success
    it starts again from the smallest.
    """
    success, collision = wifi.durations(rts_cts)
    stage = np.zeros(n, int)
    counter = rng.integers(0, wifi.window, n)
    time, delivered, sent, collided = 0.0, 0, 0, 0
    for _ in range(events):
        idle = counter.min()
        counter -= idle
        ready = np.flatnonzero(counter == 0)
        sent += len(ready)
        if len(ready) == 1:
            delivered += 1
            stage[ready] = 0
            time += idle * wifi.slot + success
        else:
            collided += len(ready)
            stage[ready] = np.minimum(stage[ready] + 1, wifi.stages)
            time += idle * wifi.slot + collision
        counter[ready] = rng.integers(0, wifi.window << stage[ready])
    return delivered * wifi.payload / time, collided / sent


# ANCHOR_END: dcf
