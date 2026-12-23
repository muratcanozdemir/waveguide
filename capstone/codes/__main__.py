"""Measure the codes: python -m codes."""

from __future__ import annotations

import argparse

from codes.link import CODES, K, errors, limit_db

POINTS = (1.0, 1.5, 2.0, 2.5, 3.0, 4.0)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="codes", description=__doc__)
    parser.add_argument("--blocks", type=int, default=1000, help="blocks per measurement")
    args = parser.parse_args(argv)

    print(f"Blocks of {K} bits at rate 1/2; Shannon's limit is {limit_db():.2f} dB")
    for title, which in (("Fraction of blocks wrong", 1), ("Bit error rate", 0)):
        print(f"\n{title}")
        print(f"{'Eb/N0':>6} " + " ".join(f"{name:>16}" for name in CODES))
        for db in POINTS:
            cells = [errors(name, db, args.blocks)[which] for name in CODES]
            print(f"{db:>4} dB " + " ".join(f"{c:>16.1e}" for c in cells))


if __name__ == "__main__":
    main()
