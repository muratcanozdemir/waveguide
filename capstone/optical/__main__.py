"""Measure the optical link: python -m optical."""

from __future__ import annotations

import argparse

import numpy as np

from optical.link import FORMATS, run_link


def main(argv=None):
    parser = argparse.ArgumentParser(prog="optical", description=__doc__)
    parser.add_argument("--trials", type=int, default=3, help="runs per measurement")
    args = parser.parse_args(argv)
    seeds = range(1, args.trials + 1)

    def ber(**settings):
        value = np.mean([run_link(seed=s, **settings).ber for s in seeds])
        return "0" if not value else "lost" if value > 0.1 else f"{value:.1e}"

    print("16QAM, 20 spans (1600 km): bits wrong against launch power")
    print(f"{'dBm':>4} {'dispersion only':>16} {'backpropagation':>16}")
    for power in (-6, -4, -2, 0, 2, 4, 6):
        a, b = (ber(spans=20, power_dbm=power, compensate=c) for c in ("dispersion", "backpropagation"))
        print(f"{power:>4} {a:>16} {b:>16}")

    print("\nReach: dispersion only at 0 dBm, then backpropagation at 2 dBm")
    print(f"{'km':>5}" + "".join(f" {m:>8}" for m in FORMATS) + "  |" + "".join(f" {m:>8}" for m in FORMATS))
    for spans in (1, 5, 10, 20, 30, 40):
        rows = [
            "".join(f" {ber(modulation=m, spans=spans, power_dbm=p, compensate=c):>8}" for m in FORMATS)
            for p, c in ((0, "dispersion"), (2, "backpropagation"))
        ]
        print(f"{spans * 80:>5}{rows[0]}  |{rows[1]}")

    def both(code, **settings):
        runs = [run_link(seed=s, code=code, **settings) for s in seeds]
        got = [np.mean([r.ber for r in runs]), np.mean([r.after_fec for r in runs])]
        return " ".join(f"{'0' if not v else f'{v:.1e}':>9}" for v in got)

    print("\n16QAM, 20 spans, rate 3/4: bits wrong before and after error correction")
    for power in (-8, -7, -6, 0, 3, 4):
        print(f"{power:>4} dBm {both('3/4', spans=20, power_dbm=power)}")

    print("\nReach at 0 dBm with each code: before and after")
    for modulation, spans in (("16QAM", 30), ("16QAM", 40), ("16QAM", 60), ("64QAM", 10), ("64QAM", 15)):
        for code in ("5/6", "3/4"):
            cells = both(code, modulation=modulation, spans=spans, power_dbm=0)
            print(f"{modulation:>6} {spans * 80:>5} km {code:>4} {cells}")

    print("\nQPSK with the dispersion left in")
    for spans in (0, 1, 2):
        print(f"{spans * 80:>5} km {ber(modulation='QPSK', spans=spans, power_dbm=0, compensate='none'):>8}")

    print("\n16QAM, 10 spans: the two lasers' linewidth")
    for linewidth in (0, 100e3, 1e6, 3e6, 10e6):
        print(f"{linewidth / 1e3:>6.0f} kHz {ber(power_dbm=-1, linewidth_hz=linewidth):>8}")


if __name__ == "__main__":
    main()
