"""A whole pass: find the carrier as the satellite rises, follow it, and adapt the coding."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from adaptive.link import TABLE, Scheme, choose

from satellite import budget, receiver
from satellite.budget import CARRIER, DRY, SYMBOL_RATE, Rain
from satellite.orbit import Pass

OVERHEAD = Pass()
UPDATE = 0.5  # seconds between looks at the pilots
OSCILLATOR_HZ = 150e3  # error of the dish's cheap down-converter
FRAME = receiver.SLOT + 2 * receiver.PILOTS  # symbols, of which SLOT carry data


@dataclass
class Carrier:
    times: np.ndarray
    true: np.ndarray  # Hz
    estimate: np.ndarray  # Hz, the tracker's prediction before each look

    @property
    def error(self):
        return self.estimate - self.true


def follow(orbit: Pass, rain: Rain = DRY, second_order: bool = True, seed: int = 1) -> Carrier:
    """Acquire on the preamble at the start of the pass, then track from the pilots."""
    rng = np.random.default_rng(seed)
    times = np.arange(-orbit.half, orbit.half, UPDATE)
    true = orbit.doppler(times, CARRIER) + OSCILLATOR_HZ
    snr = budget.snr_db(orbit, times, rain)
    first = receiver.through(receiver.known(receiver.PREAMBLE), snr[0], true[0], rng)
    tracker = receiver.Tracker(receiver.acquire(first), second_order=second_order)
    estimate = np.empty(len(times))
    estimate[0] = tracker.frequency
    for i in range(1, len(times)):
        estimate[i] = tracker.frequency + tracker.rate * UPDATE
        # A look: what is left of the carrier error in a preamble's length of known symbols.
        left = receiver.through(receiver.known(receiver.PREAMBLE), snr[i], true[i] - estimate[i], rng)
        tracker.step(estimate[i] + receiver.acquire(left), UPDATE)
    return Carrier(times, true, estimate)


@dataclass
class Result:
    times: np.ndarray
    snr_db: np.ndarray
    efficiency: np.ndarray  # information bits delivered per symbol of the frame
    failed: int
    frames: int
    schemes: list
    carrier: Carrier

    def _gigabytes(self, per_symbol) -> float:
        step = self.times[1] - self.times[0]
        return float(np.sum(per_symbol) * step * SYMBOL_RATE / 8e9)

    @property
    def gigabytes(self) -> float:
        return self._gigabytes(self.efficiency)

    @property
    def shannon_gigabytes(self) -> float:
        """What the same pass could have carried at capacity."""
        return self._gigabytes(np.log2(1 + 10 ** (self.snr_db / 10)))


# ANCHOR: adapt
def run_pass(
    orbit: Pass = OVERHEAD,
    rain: Rain = DRY,
    mode: str = "adaptive",
    margin_db: float = 1.0,
    delay: float = 1.0,
    step: float = 5.0,
    frames: int = 4,
    tracking: str = "second order",
    seed: int = 1,
) -> Result:
    """At each step choose a scheme, and send a few real frames to see what gets through.

    "adaptive" chooses from the SNR reported delay seconds ago, less a margin. "constant"
    uses all pass long the scheme that the lowest, clear sky part of it can bear.
    tracking is "second order", "first order" or "none".
    """
    if tracking not in ("second order", "first order", "none"):
        raise ValueError(f"unknown tracking {tracking!r}")
    rng = np.random.default_rng(seed)
    carrier = follow(orbit, rain, tracking != "first order", seed)
    # What is left of the carrier error once the receiver has done what it does.
    residual = carrier.true if tracking == "none" else -carrier.error
    times = np.arange(-orbit.half + step / 2, orbit.half, step)
    snr = budget.snr_db(orbit, times, rain)
    worst = float(budget.snr_db(orbit, orbit.half))
    efficiency = np.zeros(len(times))
    chosen, failed = [], 0
    for i, t in enumerate(times):
        if mode == "adaptive":
            reported = float(budget.snr_db(orbit, max(t - delay, -orbit.half), rain))
        elif mode == "constant":
            reported = worst
        else:
            raise ValueError(f"unknown mode {mode!r}")
        scheme: Scheme = choose(reported - margin_db, TABLE)
        chosen.append(scheme)
        left = float(np.interp(t, carrier.times, residual))
        good = 0
        for _ in range(frames):
            bits = rng.integers(0, 2, scheme.block)
            got, _ = receiver.read_frame(
                receiver.through(receiver.send_frame(bits, scheme), snr[i], left, rng), scheme
            )
            good += bool(np.array_equal(got, bits))
        failed += frames - good
        efficiency[i] = good / frames * scheme.block / FRAME
    return Result(times, snr, efficiency, failed, frames * len(times), chosen, carrier)


# ANCHOR_END: adapt
