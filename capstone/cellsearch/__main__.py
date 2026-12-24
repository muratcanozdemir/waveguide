"""Measure cell search and random access: python -m cellsearch."""

from __future__ import annotations

import argparse

import numpy as np

from cellsearch import access
from cellsearch.block import RATE, Cell, samples_to_grid
from cellsearch.message import Mib
from cellsearch.search import air, primary_search, read_broadcast, search, secondary_search


def trial(snr_db: float, seed: int):
    """One cell at a random place, time and carrier error: which steps succeed."""
    rng = np.random.default_rng(seed)
    cell = Cell(int(rng.integers(1008)), int(rng.integers(8)), Mib(frame=int(rng.integers(1024))))
    start = int(rng.integers(100, 8000))
    offset = float(rng.uniform(-17e3, 17e3))
    samples = air([(cell, start, 0)], snr_db, rng, offset)
    peaks, _ = primary_search(samples, 1)
    timed = bool(peaks) and peaks[0].n_id2 == cell.n_id2 and abs(peaks[0].start - start) <= 4
    # The later steps, each given everything before it, to see what each can stand.
    turned = samples * np.exp(-2j * np.pi * offset / RATE * np.arange(len(samples)))
    values = samples_to_grid(turned, start)
    secondary = secondary_search(values, cell.n_id2)[0] == cell.n_id1
    broadcast = read_broadcast(values, cell.identity)[1] == cell.mib
    found, _ = search(samples, 1)
    whole = bool(found) and found[0].cell == cell
    return timed, secondary, broadcast, whole, abs(found[0].offset - offset) if whole else np.nan


def preambles(snr_db: float, trials: int):
    """Fraction heard at the right distance, false ones per occasion, and the distance's error."""
    heard, false, errors = 0, 0, []
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        preamble, distance = int(rng.integers(64)), float(rng.uniform(0, 15_000))
        got = access.detect(access.receive([(preamble, distance, 1.0)], snr_db, rng))
        right = [h for h in got if h.preamble == preamble and abs(h.distance_m - distance) < 150]
        heard += len(right)
        false += len(got) - len(right)
        errors += [abs(h.distance_m - distance) for h in right]
    return heard / trials, false / trials, float(np.mean(errors)) if errors else float("nan")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cellsearch", description=__doc__)
    parser.add_argument("--trials", type=int, default=200)
    args = parser.parse_args(argv)

    print("One block, one antenna: percent right at each step, SNR per subcarrier")
    print(f"{'dB':>4} {'primary':>8} {'secondary':>9} {'message':>8} {'all':>5} {'carrier, Hz':>12}")
    for snr in (3, 0, -3, -6, -8, -10):
        results = np.array([trial(snr, s) for s in range(args.trials)], float)
        shares = 100 * results[:, :4].mean(axis=0)
        error = np.nanmean(results[:, 4]) if np.isfinite(results[:, 4]).any() else float("nan")
        print(f"{snr:>4} {shares[0]:8.0f} {shares[1]:9.0f} {shares[2]:8.0f} {shares[3]:5.0f} {error:12.0f}")

    print("\nRandom access: one phone up to 15 km away")
    print(f"{'dB':>4} {'heard':>6} {'false':>6} {'error, m':>9}")
    for snr in (-12, -15, -18, -21):
        heard, false, error = preambles(snr, 2 * args.trials)
        print(f"{snr:>4} {heard:6.1%} {false:6.3f} {error:9.0f}")

    print("\nTwo phones picking among 64 preambles at once, and more")
    for phones in (2, 5, 10, 30):
        print(f"{phones:>3} phones: {access.collision_chance(phones):.1%} chance a given one collides")


if __name__ == "__main__":
    main()
