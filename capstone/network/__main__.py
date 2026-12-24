"""Measure the packet network: python -m network."""

from __future__ import annotations

import argparse

import numpy as np

from network.scenario import run

KILOBITS = 12


def main(argv=None):
    parser = argparse.ArgumentParser(prog="network", description=__doc__)
    parser.add_argument("--trials", type=int, default=10, help="runs per measurement")
    parser.add_argument("--seconds", type=float, default=30.0)
    args = parser.parse_args(argv)

    def measure(**how):
        """Mean Mbit/s of each user and A's round trip in ms, after the first quarter."""
        results = [run(args.seconds, seed=seed, **how) for seed in range(args.trials)]
        start = len(results[0].times) // 4
        rates = [
            np.mean([r.rates[i][start:].mean() for r in results]) * KILOBITS / 1000
            for i in range(len(results[0].rates))
        ]
        return rates, 1000 * np.mean([r.round_trips[0] for r in results])

    print("One user, loss on the radio link: Mbit/s")
    print(f"{'loss':>5} {'no retries':>11} {'3 retries':>10}")
    for loss in (0.0, 0.001, 0.01, 0.05, 0.2):
        cells = [measure(flows=1, loss=loss, retries=n)[0][0] for n in (0, 3)]
        print(f"{loss:>5.1%} {cells[0]:11.2f} {cells[1]:10.2f}")

    print("\nTwo users: the size of the backbone's buffer")
    print(f"{'places':>6} {'control':>8} {'A':>5} {'C':>5} {'round trip':>11}")
    for places in (10, 30, 200):
        for control in ("reno", "delay"):
            (a, c), trip = measure(places=places, control=control, other=control)
            print(f"{places:>6} {control:>8} {a:5.2f} {c:5.2f} {trip:8.0f} ms")

    print("\nReno against delay, by how the routers queue: Mbit/s and each one's round trip")
    print(f"{'places':>6} {'queue':>6} {'reno':>5} {'delay':>6} {'round trip of delay':>20}")
    for places in (30, 200):
        for discipline in ("tail", "early", "fair"):
            how = dict(control="delay", other="reno", places=places, discipline=discipline)
            (delay, reno), trip = measure(**how)
            print(f"{places:>6} {discipline:>6} {reno:5.2f} {delay:6.2f} {trip:17.0f} ms")


if __name__ == "__main__":
    main()
