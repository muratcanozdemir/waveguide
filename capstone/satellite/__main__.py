"""Measure the satellite link: python -m satellite."""

from __future__ import annotations

import argparse

import numpy as np

from satellite import budget
from satellite.budget import CARRIER, DRY, Rain
from satellite.orbit import Pass
from satellite.session import follow, run_pass


def main(argv=None):
    parser = argparse.ArgumentParser(prog="satellite", description=__doc__)
    parser.add_argument("--frames", type=int, default=16, help="frames sent at each step")
    args = parser.parse_args(argv)
    orbit = Pass()

    print(f"A pass to {orbit.highest_deg:.0f} degrees, {2 * orbit.half:.0f} s above 10 degrees")
    print(f"{'s':>5} {'elevation':>9} {'km':>6} {'Doppler kHz':>12} {'Es/N0 dB':>9}")
    for t in np.linspace(-orbit.half, orbit.half, 7):
        print(
            f"{t:5.0f} {orbit.elevation_deg(t):9.1f} {orbit.distance(t) / 1e3:6.0f} "
            f"{orbit.doppler(t, CARRIER) / 1e3:12.1f} {budget.snr_db(orbit, t):9.1f}"
        )

    print("\nCarrier left over after tracking, Hz")
    for name, second in (("first order", False), ("second order", True)):
        error = follow(orbit, second_order=second).error[20:]
        print(f"{name:>13}: rms {np.sqrt(np.mean(error**2)):6.0f}, worst {np.abs(error).max():6.0f}")

    def row(rain=DRY, **settings):
        r = run_pass(orbit, rain, frames=args.frames, **settings)
        return f"{r.gigabytes:5.2f} GB, {100 * r.failed / r.frames:4.1f} % of frames lost"

    clear = run_pass(orbit, frames=1)
    print(f"\nData in the pass; Shannon's limit {clear.shannon_gigabytes:.2f} GB")
    print(f"  fixed scheme          {row(mode='constant')}")
    for margin in (0, 1, 2):
        print(f"  adaptive, margin {margin} dB {row(margin_db=margin)}")
    for tracking in ("first order", "none"):
        print(f"  tracking: {tracking:11} {row(tracking=tracking)}")

    print("\nA shower a minute after the highest point: fixed scheme, then adaptive by the report's age")
    for peak in (3, 6, 10):
        rain = Rain(peak)
        print(f"{peak:>3} dB  fixed       {row(rain, mode='constant')}")
        for delay in (0.02, 5, 20):
            print(f"       {delay:>5} s old {row(rain, delay=delay)}")


if __name__ == "__main__":
    main()
