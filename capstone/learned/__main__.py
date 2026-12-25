"""Compare the receivers: python -m learned."""

from __future__ import annotations

import argparse

import numpy as np

from learned.compare import CASES, NAMES, compare


def main(argv=None):
    parser = argparse.ArgumentParser(prog="learned", description=__doc__)
    parser.add_argument("--seeds", type=int, default=3, help="links per measurement")
    args = parser.parse_args(argv)
    print("Percentage of bits wrong, by the number of training symbols")
    for name, link in CASES.items():
        print(f"\n{name}\n{'training':>9}" + "".join(f"{n:>22}" for n in NAMES))
        for training in (250, 1000, 4000, 16000):
            wrong = np.mean([compare(link, training, seed=seed) for seed in range(args.seeds)], axis=0)
            print(f"{training:>9}" + "".join(f"{100 * value:22.2f}" for value in wrong), flush=True)


if __name__ == "__main__":
    main()
