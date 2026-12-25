"""Measure the passive radar: python -m passive.

With the two channels of a recording (8-bit integers, I then Q), follow what moves in them:
python -m passive SURVEILLANCE REFERENCE --rate 2048000 --carrier 509e6.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from passive import radar, sim


def load(path: str, start: int = 0, count: int = -1):
    """complex64 from a file of signed bytes. A last byte without its partner is left out."""
    raw = np.fromfile(path, np.int8, 2 * count if count > 0 else -1, offset=2 * start)
    return raw[: len(raw) // 2 * 2].astype(np.float32).view(np.complex64)


def follow(surveillance: str, reference: str, rate: float, carrier: float, seconds: float = 4.0):
    """The tracks in two recordings, and the lag between them."""
    size = int(seconds * rate)
    shift = radar.lag(load(reference, 0, 1 << 20), load(surveillance, 0, 1 << 20))
    frames, at = [], max(-shift, 0)
    while True:
        r, s = load(reference, at, size), load(surveillance, at + shift, size)
        if len(r) < size or len(s) < size:
            break
        frames += radar.watch(s, r, rate, 120, 60.0, seconds)
        at += size
    return shift, radar.tracks(frames), len(frames)


def found_fraction(echo_db: float, seconds: float, trials: int) -> float:
    good = 0
    for seed in range(trials):
        rng = np.random.default_rng(seed)
        reference, surveillance = sim.scene(seconds, [(14.0, 13.6, echo_db)], rng)
        left = radar.cancel(surveillance, reference)
        found = radar.detect(*radar.delay_doppler(left, reference, sim.RATE, 40, 30, 512), still=1.0)
        good += any(abs(d.delay - 14) < 1.5 and abs(d.doppler - 13.6) < 1 for d in found)
    return good / trials


def main(argv=None):
    parser = argparse.ArgumentParser(prog="passive", description=__doc__)
    parser.add_argument("surveillance", nargs="?")
    parser.add_argument("reference", nargs="?")
    parser.add_argument("--rate", type=float, default=2_048_000)
    parser.add_argument("--carrier", type=float, default=509e6)
    parser.add_argument("--trials", type=int, default=20)
    args = parser.parse_args(argv)
    if args.surveillance:
        if not args.reference:
            parser.error("give both channels")
        for path in (args.surveillance, args.reference):
            if not Path(path).is_file() or Path(path).stat().st_size < 2:
                parser.error(f"{path}: not a recording")
        shift, found, count = follow(args.surveillance, args.reference, args.rate, args.carrier)
        print(f"lag {shift} samples, {count} frames of 4 s")
        for track in found:
            doppler, delay = radar.motion(track, 4.0, args.rate, args.carrier)
            first, last = track[0][1], track[-1][1]
            metres = radar.LIGHT / args.rate
            print(
                f"  {len(track)} frames: {first.delay * metres / 1000:.2f} to "
                f"{last.delay * metres / 1000:.2f} km of extra path, "
                f"{np.median([d.strength for _, d in track]):.0f} dB; shortening {doppler:.1f} m/s "
                f"by Doppler, {delay:.1f} m/s by delay"
            )
        return
    levels = (-60, -55, -50, -45, -40, -35)
    print("Fraction of trials in which the ship is found, against its echo below the direct signal")
    print(f"{'time':>6}" + "".join(f"{db:>6} dB" for db in levels))
    for seconds in (0.5, 2.0, 4.0):
        row = (found_fraction(db, seconds, args.trials) for db in levels)
        print(f"{seconds:>4.1f} s" + "".join(f"{value:9.2f}" for value in row))


if __name__ == "__main__":
    main()
