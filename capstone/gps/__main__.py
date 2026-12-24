"""Measure GPS acquisition: python -m gps."""

from __future__ import annotations

import argparse

import numpy as np

from gps.acquisition import BLOCK, SATELLITES, SPREAD, acquire, acquire_in_turn, antenna, sky

SETTINGS = ((1, 1), (1, 10), (10, 1), (5, 2))  # coherent ms, looks


def measure(cn0: float, coherent: int, looks: int, trials: int):
    """Fraction of satellites found where they are, and of absent ones reported."""
    hits = present = false = absent = 0
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        # All equally strong, so that the figure belongs to one C/N0.
        truth = {s.prn: s.__class__(s.prn, cn0, s.doppler, s.delay) for s in sky(4, cn0, rng)}
        for got in acquire(antenna(truth.values(), coherent * looks, rng), coherent, looks):
            want = truth.get(got.prn)
            if want is None:
                absent += 1
                false += got.found
                continue
            present += 1
            off = (got.delay - want.delay + BLOCK // 2) % BLOCK - BLOCK // 2
            near = abs(off) <= 2 and abs(got.doppler - want.doppler) <= 500 / coherent
            hits += got.found and near
    return hits / present, false / absent


def near_far(gap: float, search, trials: int) -> float:
    """Fraction of the three weaker satellites found when a fourth is gap dB stronger."""
    hits = 0
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        first, *others = sky(4, 42, rng)
        strong = type(first)(first.prn, 42 + gap, first.doppler, first.delay)
        weak = {s.prn: type(s)(s.prn, 42, s.doppler, s.delay) for s in others}
        for got in search(antenna([strong, *weak.values()], 10, rng), 1, 10):
            want = weak.get(got.prn)
            if want and got.found:
                off = (got.delay - want.delay + BLOCK // 2) % BLOCK - BLOCK // 2
                hits += abs(off) <= 2 and abs(got.doppler - want.doppler) <= 500
    return hits / (3 * trials)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gps", description=__doc__)
    parser.add_argument("--trials", type=int, default=50, help="skies per measurement")
    args = parser.parse_args(argv)

    head = " ".join(f"{f'{c} ms x {n}':>10}" for c, n in SETTINGS)
    print(f"Fraction of satellites found (and of the other {len(SATELLITES) - 4} reported)")
    print(f"{'C/N0':>6} {head}")
    for cn0 in (35, 38, 41, 44, 47, 50):
        cells = [measure(cn0, c, n, args.trials) for c, n in SETTINGS]
        print(f"{cn0:>6} " + " ".join(f"{f'{hit:.2f} ({false:.2f})':>10}" for hit, false in cells))
    print("\nOne satellite much stronger than the other three, at 42 dB-Hz: fraction of those found")
    print(f"{'stronger by':>12} {'one search':>11} {'in turn':>8}")
    for gap in (10, 14, 18, 22):
        cells = [near_far(gap, search, args.trials) for search in (acquire, acquire_in_turn)]
        print(f"{gap:>9} dB {cells[0]:11.2f} {cells[1]:8.2f}")

    print(f"\nSearched: {len(SATELLITES)} codes, {BLOCK} delays, Doppler within {SPREAD} Hz")


if __name__ == "__main__":
    main()
