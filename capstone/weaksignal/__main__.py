"""Measure the weak-signal link: python -m weaksignal."""

from __future__ import annotations

import argparse

import numpy as np

from weaksignal.radio import SPACING, Station, band
from weaksignal.receiver import receive

TEXT = "CQ WAVEGUIDE"


def decoded(snr_db: float, trials: int, above_db: float | None = None, passes: int = 3):
    """Fraction of slots in which the message is read, and how many wrong texts appear.

    With above_db, another station that much stronger sits three tones higher.
    """
    right = wrong = 0
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        frequency = float(rng.uniform(300, 2400))
        start = float(rng.uniform(0.2, 2.0))
        stations = [Station(TEXT, frequency, start, snr_db)]
        if above_db is not None:
            stations.append(Station("BIG SIGNAL", frequency + 3 * SPACING, start, snr_db + above_db))
        sent = {s.text for s in stations}
        heard = {h.text for h in receive(band(stations, rng), passes)}
        right += TEXT in heard
        wrong += len(heard - sent)
    return right / trials, wrong


def main(argv=None):
    parser = argparse.ArgumentParser(prog="weaksignal", description=__doc__)
    parser.add_argument("--trials", type=int, default=100, help="slots per measurement")
    args = parser.parse_args(argv)

    print("One station: fraction of slots read (and wrong texts)")
    print(f"{'SNR':>8} {'read':>6} {'wrong':>6}")
    for snr in (-16, -18, -19, -20, -21, -22):
        right, wrong = decoded(snr, args.trials)
        print(f"{snr:>5} dB {right:>6.2f} {wrong:>6}")

    print("\nA station at -14 dB under a stronger one three tones away: fraction read")
    print(f"{'stronger':>8} {'one pass':>9} {'subtracting':>12}")
    for above in (6, 12, 18):
        once = decoded(-14, args.trials, above, passes=1)[0]
        again = decoded(-14, args.trials, above)[0]
        print(f"{above:>5} dB {once:>9.2f} {again:>12.2f}")


if __name__ == "__main__":
    main()
