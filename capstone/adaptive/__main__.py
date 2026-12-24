"""Measure the adaptive link: python -m adaptive."""

from __future__ import annotations

import argparse

import numpy as np
from stage13_information_theory.signals import ergodic_capacity_rayleigh

from adaptive.link import CONV_TABLE, TABLE, simulate


def main(argv=None):
    parser = argparse.ArgumentParser(prog="adaptive", description=__doc__)
    parser.add_argument("--blocks", type=int, default=500, help="blocks per measurement")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    def run(snr_db, **options):
        return simulate(snr_db, np.random.default_rng(args.seed), blocks=args.blocks, **options)

    print("Rayleigh fading: information bits per symbol")
    print(
        f"{'SNR':>5} {'Shannon':>8} {'adaptive':>9} {'QPSK 1/2':>9} {'16QAM 1/2':>10} "
        f"{'64QAM 2/3':>10} {'1st fail':>9} {'lost':>7}"
    )
    for db in (0, 5, 10, 15, 20, 25):
        got = run(db)
        fixed = [run(db, fixed=TABLE[i]).throughput for i in (1, 3, 5)]
        bound = ergodic_capacity_rayleigh(10 ** (db / 10))
        print(
            f"{db:>2} dB {bound:8.2f} {got.throughput:9.2f} {fixed[0]:9.2f} {fixed[1]:10.2f} "
            f"{fixed[2]:10.2f} {got.first_error_rate:9.3f} {got.loss_rate:7.4f}"
        )

    print("\nThe convolutional code against LDPC: information bits per symbol")
    print(f"{'SNR':>5} {'conv':>7} {'LDPC':>7}")
    for db in (0, 5, 10, 15, 20, 25):
        got = [run(db, table=table).throughput for table in (CONV_TABLE, TABLE)]
        print(f"{db:>2} dB {got[0]:7.2f} {got[1]:7.2f}")

    print("\nHARQ without fading, 16-QAM 3/4 (made for 10.8 dB): bits per symbol (fraction lost)")
    print(f"{'SNR':>5} {'none':>13} {'chase':>13} {'incremental':>13}")
    for db in (4, 7, 9, 11):
        cells = []
        for harq in ("none", "chase", "incremental"):
            got = run(db, fixed=TABLE[4], fading=False, harq=harq)
            cells.append(f"{got.throughput:.2f} ({got.loss_rate:.2f})")
        print(f"{db:>2} dB " + " ".join(f"{c:>13}" for c in cells))

    print("\n15 dB, a channel report that is wrong: throughput (first transmissions that fail)")
    print(f"{'error':>6} {'no outer loop':>14} {'outer loop':>14}")
    for error in (-4, 0, 4):
        cells = []
        for step in (0.0, 0.5):
            got = run(15, report_error_db=error, step_db=step)
            cells.append(f"{got.throughput:.2f} ({got.first_error_rate:.2f})")
        print(f"{error:>3} dB " + " ".join(f"{c:>14}" for c in cells))

    print("\n15 dB, how fast the channel changes (Doppler, cycles per slot)")
    print(f"{'Doppler':>8} {'bits/symbol':>12}")
    for doppler in (0.001, 0.01, 0.05, 0.2):
        print(f"{doppler:>8} {run(15, doppler=doppler).throughput:12.2f}")


if __name__ == "__main__":
    main()
