"""Measure the whole stack: python -m stack."""

from __future__ import annotations

import argparse

import numpy as np

from stack import sim
from stack.radio import SCHEDULERS


def main(argv=None):
    parser = argparse.ArgumentParser(prog="stack", description=__doc__)
    parser.add_argument("--seeds", type=int, default=8, help="runs per measurement")
    args = parser.parse_args(argv)

    def measure(title, **how):
        runs = [sim.run(seed=seed, **how) for seed in range(1, args.seeds + 1)]
        values = [(r.megabytes, r.stall, 100 * r.missing, 1000 * r.mouth_to_ear) for r in runs]
        megabytes, stall, missing, delay = np.mean(values, axis=0)
        print(f"{title:<28}{megabytes:8.2f}{stall:10.2f}{missing:12.1f}{delay:12.0f}")

    def heading(name):
        print(f"\n{name:<28}{'MB':>8}{'stall, s':>10}{'missing, %':>12}{'delay, ms':>12}")

    heading("Time in a tunnel")
    for seconds in (0.0, 0.5, 1.0, 2.0, 3.0):
        measure(f"{seconds} s", tunnel=seconds)
    heading("Tries the radio makes")
    for attempts in (1, 2, 3, 4):
        measure(str(attempts), tunnel=0, attempts=attempts)
    heading("Scheduler")
    for scheduler in SCHEDULERS:
        measure(scheduler, tunnel=0, scheduler=scheduler)
    heading("Voice goes first")
    for priority in (True, False):
        measure("yes" if priority else "no", tunnel=0, priority=priority)


if __name__ == "__main__":
    main()
