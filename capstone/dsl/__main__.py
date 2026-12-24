"""Measure the DSL modem: python -m dsl."""

from __future__ import annotations

import argparse

import numpy as np

from dsl import loading, modem
from dsl.session import CODING_GAIN_DB, GAP_DB, MARGIN_DB, connect, limits, loaded, rate, repair, send, train

GAP = GAP_DB + MARGIN_DB - CODING_GAIN_DB
STATION = (810e3, -95.0, 10e3)


def session(channel=None, seed=1, gap_db=GAP, **options):
    path = connect(channel or modem.Line(), **options)
    rng = np.random.default_rng(seed)
    gains, gain = train(path, rng)
    bits, power = loaded(gain, gap_db)
    return path, rng, gains, gain, bits, power


def mbit(channel=None, **options):
    return f"{rate(session(channel, **options)[4]) / 1e6:5.1f}"


def main(argv=None):
    argparse.ArgumentParser(prog="dsl", description=__doc__).parse_args(argv)

    print("Mbit/s down, 0.4 mm line, 10 other DSL lines, 6 dB margin")
    print(f"{'km':>4} {'ADSL':>5} {'ADSL2+':>6}")
    for km in (0.5, 1, 2, 3, 4, 5):
        print(f"{km:>4} {mbit(modem.Line(km), band='ADSL')} {mbit(modem.Line(km)):>6}")

    print("\nCyclic prefix, samples, without and with the shortening filter")
    print(f"{'km':>4} {'prefix':>6} {'none':>5} {'TEQ':>5}")
    for km in (1, 2, 4):
        for prefix in (0, 16, 64):
            a, b = (mbit(modem.Line(km), prefix=prefix, teq=teq) for teq in (False, True))
            print(f"{km:>4} {prefix:>6} {a} {b}")

    print("\nCrosstalk and bridged taps, 2 km")
    for disturbers in (0, 1, 10, 49):
        print(f"{disturbers:>3} other lines  {mbit(modem.Line(2, disturbers=disturbers))}")
    for tap in (0.05, 0.1, 0.3):
        print(f"{tap * 1000:>3.0f} m tap      {mbit(modem.Line(2, tap_km=tap))}")

    print("\nThe same power shared out three ways, 3 km")
    path, _, _, gain, bits, _ = session(modem.Line(3))
    print(f"loaded by the greedy rule  {rate(bits) / 1e6:5.1f}")

    def flat(b):
        return rate(loading.evenly(gain, GAP, *limits(), b)[0])

    best = max(range(2, 16), key=flat)
    for b in (2, 4, best):
        print(f"{b:>2} bits on every tone that can  {flat(b) / 1e6:5.1f}")
    print("\nThe gap: loaded for the gap, bits wrong measured, 2 km, no margin and no code")
    for gap_db in (3.0, 6.0, 8.0, 9.8):
        path, rng, gains, _, bits, power = session(gap_db=gap_db)
        ber = send(path, bits, power, gains, rng, 200).ber
        print(f"{gap_db:4.1f} dB {rate(bits) / 1e6:5.1f} Mbit/s  {ber:.1e}")

    print("\nA broadcast station comes on the air after training, 2 km")
    path, rng, gains, _, bits, power = session()
    fixed = repair(path, bits, power, gains, [STATION], GAP, rng)
    print(
        f"tones spoilt {len(fixed.bad)}, rate {rate(bits) / 1e6:.2f} then {rate(fixed.bits) / 1e6:.2f} Mbit/s"
    )
    print(f"bits wrong before swapping {fixed.before.ber:.1e}, after {fixed.after.ber:.1e}")


if __name__ == "__main__":
    main()
