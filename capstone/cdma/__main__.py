"""Measure the CDMA link: python -m cdma."""

from __future__ import annotations

import argparse

import numpy as np

from cdma.downlink import PATHS, downlink
from cdma.uplink import uplink


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cdma", description=__doc__)
    parser.add_argument("--trials", type=int, default=40, help="channels per measurement")
    args = parser.parse_args(argv)
    seeds = range(args.trials)

    print("Downlink, 8 users, Eb/N0 10 dB: fraction of bits wrong")
    print(f"{'paths':>6} {'1 finger':>9} {'2':>8} {'4':>8}")
    for paths in PATHS:
        cells = [np.mean([downlink(8, f, paths, seed=s).errors for s in seeds]) for f in (1, 2, 4)]
        print(f"{paths:>6} " + " ".join(f"{c:8.2%}" for c in cells))

    print("\nDownlink with hardly any noise, four paths: the users disturb one another")
    print(f"{'users':>6} {'1 finger':>9} {'4':>8}")
    for users in (1, 4, 16, 48):
        cells = [np.mean([downlink(users, f, "four", 30, seed=s).errors for s in seeds]) for f in (1, 4)]
        print(f"{users:>6} {cells[0]:9.2%} {cells[1]:8.2%}")

    print("\nUplink, path losses spread over 20 dB: fraction of bits wrong")
    print(f"{'phones':>6} {'no control':>11} {'control':>8} {'all equally near':>17}")
    for phones in (4, 8, 16, 24):
        spread = list(np.linspace(0, 20, phones))
        runs = max(args.trials // 10, 1)
        cells = [
            np.mean([uplink(d, c, seed=s).errors.mean() for s in range(runs)])
            for d, c in ((spread, False), (spread, True), ([0.0] * phones, True))
        ]
        print(f"{phones:>6} {cells[0]:11.2%} {cells[1]:8.2%} {cells[2]:17.2%}")


if __name__ == "__main__":
    main()
