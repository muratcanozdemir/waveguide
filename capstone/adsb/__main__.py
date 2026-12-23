"""Measure the ADS-B receiver: python -m adsb."""

from __future__ import annotations

import argparse

import numpy as np

from adsb.radio import receive
from adsb.sky import fleet, listen


def main(argv=None):
    parser = argparse.ArgumentParser(prog="adsb", description=__doc__)
    parser.add_argument("--trials", type=int, default=30, help="skies per measurement")
    args = parser.parse_args(argv)

    def decoded(snr_db, count=10, milliseconds=200.0, correct=True):
        good = total = wrong = 0
        for seed in range(args.trials):
            rng = np.random.default_rng(seed)
            samples, sent = listen(fleet(count, rng), milliseconds, snr_db, rng)
            real = {bits.tobytes() for bits, _ in sent}
            found = receive(samples, correct)
            hits = sum(bits.tobytes() in real for _, bits, _ in found)
            good, total, wrong = good + hits, total + len(sent), wrong + len(found) - hits
        return good / total, wrong

    print("Fraction of messages decoded, few overlaps")
    print(f"{'SNR':>6} {'as heard':>9} {'one bit repaired':>17}")
    for db in (6, 8, 10, 12, 15):
        print(f"{db:>3} dB {decoded(db, correct=False)[0]:9.2f} {decoded(db)[0]:17.2f}")

    print("\nCrowding at 20 dB: 40 messages in less and less time")
    print(f"{'time':>7} {'decoded':>8} {'wrong accepted':>15}")
    for ms in (100.0, 20.0, 10.0, 6.0):
        good, wrong = decoded(20, milliseconds=ms)
        print(f"{ms:>4.0f} ms {good:8.2f} {wrong:15d}")


if __name__ == "__main__":
    main()
