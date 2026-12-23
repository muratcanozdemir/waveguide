"""Measure the position fix: python -m gpsfix."""

from __future__ import annotations

import argparse

import numpy as np

from gpsfix.orbits import local
from gpsfix.radio import IONOSPHERE, record, visible
from gpsfix.receiver import receive

PLACE = (41.0, 29.0)


def measure(trials: int, cn0: float = 45.0, count: int = 12, ionosphere: float = 0.0):
    """Errors of the averaged fix over recordings at different hours.

    Returns the fraction of recordings that gave a fix, and the RMS errors across and in height.
    """
    errors = []
    for trial in range(trials):
        rng = np.random.default_rng(trial)
        time = (trial * 7 % 24) * 3600
        sky = visible(*PLACE, time, cn0)
        samples, truth = record(*PLACE, time, sky, rng, ionosphere)
        result = receive(samples, [s.prn for s in sky[:count]])
        if result.fixes:
            mean = np.mean([f.position for f in result.fixes], axis=0)
            east, north, up = local(*PLACE) @ (mean - truth)
            errors.append((np.hypot(east, north), up))
    across, height = np.sqrt(np.mean(np.square(errors), axis=0)) if errors else (np.nan, np.nan)
    return len(errors) / trials, float(across), float(height)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gpsfix", description=__doc__)
    parser.add_argument("--trials", type=int, default=12, help="recordings per measurement")
    args = parser.parse_args(argv)

    def table(title, head, rows):
        print(f"\n{title}\n{head:>12} {'fixed':>6} {'across m':>9} {'height m':>9}")
        for label, kwargs in rows:
            fixed, across, height = measure(args.trials, **kwargs)
            print(f"{label:>12} {fixed:>6.2f} {across:>9.1f} {height:>9.1f}")

    table("Signal strength", "C/N0", [(f"{c} dB-Hz", {"cn0": c}) for c in (37, 39, 41, 45, 50)])
    table("Satellites used, the highest first", "satellites", [(str(n), {"count": n}) for n in (4, 5, 6, 8)])
    table(
        "An uncorrected ionosphere",
        "delay overhead",
        [(f"{d:g} m", {"ionosphere": d}) for d in (0.0, IONOSPHERE, 3 * IONOSPHERE)],
    )


if __name__ == "__main__":
    main()
