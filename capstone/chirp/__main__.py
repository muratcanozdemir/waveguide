"""Measure the chirp link: python -m chirp."""

from __future__ import annotations

import argparse

import numpy as np

from chirp.link import impair, receive, transmit

DATA = bytes(range(20))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="chirp", description=__doc__)
    parser.add_argument("--frames", type=int, default=200, help="frames per measurement")
    args = parser.parse_args(argv)

    def lost(sf, snr_db, coded=True, ideal=False, soft=True):
        failed = 0
        for seed in range(args.frames):
            rng = np.random.default_rng(seed)
            delay, cfo = int(rng.integers(0, 4 * 2**sf)), float(rng.uniform(-20, 20))
            samples = impair(transmit(DATA, sf, coded), sf, snr_db, cfo, delay, rng)
            known = {"start": delay, "cfo": cfo} if ideal else {}
            failed += not receive(samples, len(DATA), sf, coded, soft=soft, **known).ok
        return failed / args.frames

    factors = (7, 8, 9, 10)
    head = " ".join(f"{f'SF{sf}':>5}" for sf in factors)
    print("Fraction of 20-byte frames lost, coded")
    print(f"{'SNR':>6} {head}")
    for db in (-18, -15, -12, -10, -8, -6):
        print(f"{db:>3} dB " + " ".join(f"{lost(sf, db):5.2f}" for sf in factors))

    print("\nSF8: what the code and synchronisation cost")
    print(f"{'SNR':>6} {'soft':>5} {'hard':>5} {'uncoded':>8} {'soft, told the timing and offset':>33}")
    for db in (-14, -13, -12, -11, -10):
        hard, uncoded = lost(8, db, soft=False), lost(8, db, coded=False)
        print(f"{db:>3} dB {lost(8, db):5.2f} {hard:5.2f} {uncoded:8.2f} {lost(8, db, ideal=True):33.2f}")

    print("\nTime on air at 125 kHz")
    for sf in factors:
        print(f"SF{sf}: {1000 * len(transmit(DATA, sf)) / 125_000:.0f} ms")


if __name__ == "__main__":
    main()
