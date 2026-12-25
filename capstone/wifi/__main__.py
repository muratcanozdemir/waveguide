"""Measure the Wi-Fi receiver: python -m wifi."""

from __future__ import annotations

import argparse

import numpy as np

from wifi import mac, phy
from wifi.air import through
from wifi.receiver import receive


def read_fraction(mbps: int, snr_db: float, echo: float, trials: int, length: int = 200) -> float:
    good = 0
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        psdu = mac.seal(rng.bytes(length - 4))
        samples = through([phy.transmit(psdu, mbps)], snr_db, rng, echo, rng.uniform(-200e3, 200e3))
        good += any(f.ok and f.psdu == psdu for f in receive(samples))
    return good / trials


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wifi", description=__doc__)
    parser.add_argument("--trials", type=int, default=100, help="frames per measurement")
    args = parser.parse_args(argv)
    levels = (4, 8, 12, 16, 20, 24, 28)

    for title, echo in (("no echoes", 0.0), ("echoes", 0.5)):
        print(f"Fraction of 200-byte frames read, {title}")
        print(f"{'Mbit/s':>7}" + "".join(f"{db:>4} dB" for db in levels))
        for mbps in phy.RATES:
            row = (read_fraction(mbps, db, echo, args.trials) for db in levels)
            print(f"{mbps:>7}" + "".join(f"{value:7.2f}" for value in row))
        print()


if __name__ == "__main__":
    main()
