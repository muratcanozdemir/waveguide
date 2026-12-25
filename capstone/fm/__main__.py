"""Measure the FM receiver: python -m fm."""

from __future__ import annotations

import argparse

import numpy as np

from fm.demo import LEFT, RIGHT, hiss_db, tune
from fm.receiver import receive
from fm.station import modulate, multiplex, on_air

NAMED = "WAVEFM  "


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fm", description=__doc__)
    parser.add_argument("--trials", type=int, default=10, help="seconds of broadcast per measurement")
    args = parser.parse_args(argv)

    left, right = tune(LEFT), tune(RIGHT)
    stereo, mono = (modulate(multiplex(left, right, "WAVEFM", pilot=p)) for p in (True, False))

    silence = modulate(multiplex(0 * left, 0 * right, "WAVEFM"))

    print("Sound over noise in dB, and the name")
    print(f"{'CNR':>6} {'mono':>5} {'stereo':>7} {'name':>6} {'mended':>7} {'a wrong letter':>15}")
    for cnr in (8, 10, 11, 12, 15, 20, 30, 40):
        quiet, wide, named, mended, wrong = [], [], 0, 0, 0
        for seed in range(args.trials):
            got = receive(on_air(mono, np.random.default_rng(seed), cnr))
            quiet.append(hiss_db(got.left, (left + right) / 2))
            iq = on_air(stereo, np.random.default_rng(seed), cnr)
            got = receive(iq, blend=False, repair=False)
            wide.append(hiss_db(got.left, left))
            named += got.name == NAMED
            got = receive(iq)
            mended += got.name == NAMED
            wrong += any(c not in ("·", want) for c, want in zip(got.name, NAMED, strict=True))
        shares = " ".join(f"{n / args.trials:{w}.2f}" for n, w in ((named, 6), (mended, 7), (wrong, 15)))
        print(f"{cnr:>3} dB {np.mean(quiet):5.0f} {np.mean(wide):7.0f} {shares}")

    print("\nBlending: hiss heard in silence, dB under a full tone, and how far apart the ears stay")
    print(f"{'CNR':>6} {'stereo':>7} {'blended':>8} {'stereo used':>12} {'separation':>11}")
    for cnr in (8, 10, 12, 15, 20):
        hiss, used = {False: [], True: []}, []
        for seed in range(args.trials):
            iq = on_air(silence, np.random.default_rng(seed), cnr)
            for blend in (False, True):
                got = receive(iq, blend=blend)
                hiss[blend].append(10 * np.log10(0.125 / np.mean(got.left**2)))
            used.append(got.blend)
        g = np.mean(used)
        apart = f"{20 * np.log10((1 + g) / (1 - g)):.0f} dB" if g < 0.99 else "full"
        print(f"{cnr:>3} dB {np.mean(hiss[False]):7.0f} {np.mean(hiss[True]):8.0f} {g:12.0%} {apart:>11}")


if __name__ == "__main__":
    main()
