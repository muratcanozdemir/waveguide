"""Measure the radar: python -m radar."""

from __future__ import annotations

import argparse

import numpy as np

from radar.processing import detect
from radar.scene import RANGE_CELL, Target, echoes

REFERENCE_DB = 0.0  # one sample's signal to noise, 10 square metres at 10 m


def near(d, t) -> bool:
    return abs(d.distance - t.distance) < 2 * RANGE_CELL and abs(d.speed - t.speed) < 1


def measure(target: Target, trials: int, reference_db: float = REFERENCE_DB):
    """Fraction of frames in which a lone target is found, and its errors when it is."""
    errors = []
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        # Shift it by up to a cell, so that the figures do not belong to one place in a cell.
        moved = Target(
            target.distance + rng.uniform(0, RANGE_CELL),
            target.speed + rng.uniform(0, 0.3),
            target.angle,
            target.size,
        )
        hits = [d for d in detect(echoes([moved], reference_db, rng)) if near(d, moved)]
        if hits:
            d = max(hits, key=lambda d: d.snr_db)
            errors.append((d.distance - moved.distance, d.speed - moved.speed, d.angle - moved.angle))
    rms = np.sqrt(np.mean(np.square(errors), axis=0)) if errors else (np.nan,) * 3
    return len(errors) / trials, rms


def resolved(apart: float, trials: int) -> float:
    """Fraction of frames in which two cars side by side are reported as two."""
    pair = [Target(30, 5, -apart / 2), Target(30, 5, apart / 2)]
    count = 0
    for seed in range(trials):
        found = detect(echoes(pair, 10, np.random.default_rng(seed)))
        count += all(any(near(d, t) and abs(d.angle - t.angle) < apart / 2 for d in found) for t in pair)
    return count / trials


def main(argv=None):
    parser = argparse.ArgumentParser(prog="radar", description=__doc__)
    parser.add_argument("--trials", type=int, default=100, help="frames per measurement")
    args = parser.parse_args(argv)

    print("One target: chance of being found, and RMS errors when it is")
    print(f"{'target':>10} {'distance':>9} {'found':>6} {'range m':>8} {'speed m/s':>10} {'angle deg':>10}")
    for name, size in (("car", 10.0), ("person", 1.0)):
        for distance in (20, 40, 60, 80, 100, 120):
            found, (r, v, a) = measure(Target(distance, 5, 10, size), args.trials)
            errors = f"{r:>8.3f} {v:>10.3f} {a:>10.1f}" if found else f"{'-':>8} {'-':>10} {'-':>10}"
            print(f"{name:>10} {distance:>7} m {found:>6.2f} {errors}")

    print("\nTwo cars at one distance and speed: fraction reported as two")
    print(f"{'apart':>6} {'resolved':>9}")
    for apart in (2, 3, 4, 6, 8, 12, 20):
        print(f"{apart:>5}° {resolved(apart, args.trials):>9.2f}")


if __name__ == "__main__":
    main()
