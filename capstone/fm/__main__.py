"""Measure the FM receiver: python -m fm."""

from __future__ import annotations

import argparse

import numpy as np

from fm.demo import LEFT, RIGHT, hiss_db, tune
from fm.receiver import receive
from fm.station import modulate, multiplex, on_air


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fm", description=__doc__)
    parser.add_argument("--trials", type=int, default=10, help="seconds of broadcast per measurement")
    args = parser.parse_args(argv)

    left, right = tune(LEFT), tune(RIGHT)
    stereo, mono = (modulate(multiplex(left, right, "WAVEFM", pilot=p)) for p in (True, False))

    print("Sound over noise in dB, and the name")
    print(f"{'CNR':>6} {'mono':>5} {'stereo':>7} {'name heard':>11}")
    for cnr in (8, 10, 12, 15, 20, 30, 40):
        quiet, wide, named = [], [], 0
        for seed in range(args.trials):
            got = receive(on_air(mono, np.random.default_rng(seed), cnr))
            quiet.append(hiss_db(got.left, (left + right) / 2))
            got = receive(on_air(stereo, np.random.default_rng(seed), cnr))
            wide.append(hiss_db(got.left, left))
            named += got.name.strip() == "WAVEFM"
        print(f"{cnr:>3} dB {np.mean(quiet):5.0f} {np.mean(wide):7.0f} {named / args.trials:11.2f}")


if __name__ == "__main__":
    main()
