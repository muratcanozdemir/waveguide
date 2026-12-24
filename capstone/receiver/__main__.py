"""Measure the single-carrier receiver: python -m receiver."""

from __future__ import annotations

import argparse

import numpy as np

from receiver.link import Impairments, impair, receive, transmit

DATA = bytes(np.random.default_rng(7).integers(0, 256, 200, dtype=np.uint8))
ROWS = [
    ("everything on", {}),
    ("no timing loop", {"timing": False}),
    ("no carrier recovery", {"carrier": False}),
    ("no equaliser", {"equaliser": False}),
]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="receiver", description=__doc__)
    parser.add_argument("--frames", type=int, default=100, help="frames per measurement")
    args = parser.parse_args(argv)

    def lost(bits_per_symbol, how, code=None, **switches):
        failed = 0
        for seed in range(args.frames):
            samples = impair(transmit(DATA, bits_per_symbol, code), how, np.random.default_rng(seed))
            failed += not receive(samples, len(DATA), bits_per_symbol, code=code, **switches).ok
        return failed / args.frames

    print("Fraction of 200-byte frames lost, no echo")
    print(f"{'Es/N0':>6} {'QPSK':>6} {'16-QAM':>7}")
    for db in (10, 12, 14, 18, 22, 26):
        how = Impairments(esn0_db=db)
        print(f"{db:>3} dB {lost(2, how):6.2f} {lost(4, how):7.2f}")

    print("\nWith error correction: fraction lost, no code and code of rate 1/2 and 3/4")
    for bits_per_symbol, name, levels in ((2, "QPSK", (3, 4, 6, 8)), (4, "16-QAM", (9, 11, 12, 14))):
        print(f"{name:>6} {'none':>6} {'1/2':>6} {'3/4':>6}")
        for db in levels:
            how = Impairments(esn0_db=db)
            cells = [lost(bits_per_symbol, how, code) for code in (None, "1/2", "3/4")]
            print(f"{db:>3} dB " + " ".join(f"{c:6.2f}" for c in cells))

    print("\nQPSK at 20 dB, fraction lost, with one part of the receiver off")
    print(f"{'':<20} {'no echo':>8} {'echo 0.5':>9}")
    for label, switches in ROWS:
        plain = lost(2, Impairments(), **switches)
        echoed = lost(2, Impairments(echo=0.5), **switches)
        print(f"{label:<20} {plain:8.2f} {echoed:9.2f}")


if __name__ == "__main__":
    main()
