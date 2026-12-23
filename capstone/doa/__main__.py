"""Measure direction finding: python -m doa."""

from __future__ import annotations

import argparse

import numpy as np

from doa.array import receive
from doa.methods import bound, estimate

METHODS = ("beamformer", "capon", "music")
ANTENNAS = 8
SNAPSHOTS = 200


def resolved(method: str, apart: float, trials: int, snr_db: float = 10.0, **kwargs):
    """Fraction of trials in which two transmitters are each found within half their spacing."""
    truth = [-apart / 2, apart / 2]
    subarray = kwargs.pop("subarray", None)
    count = 0
    for seed in range(trials):
        heard = receive(truth, snr_db, ANTENNAS, SNAPSHOTS, np.random.default_rng(seed), **kwargs)
        found, _ = estimate(heard, method, sources=2, subarray=subarray)
        count += len(found) == 2 and all(abs(f - t) < apart / 2 for f, t in zip(found, truth, strict=True))
    return count / trials


def spread(snr_db: float, trials: int, angle: float = 10.1, **kwargs):
    """RMS error in degrees of MUSIC on one transmitter."""
    errors = []
    for seed in range(trials):
        heard = receive([angle], snr_db, ANTENNAS, SNAPSHOTS, np.random.default_rng(seed), **kwargs)
        errors.append(estimate(heard, "music", sources=1)[0][0] - angle)
    return float(np.sqrt(np.mean(np.square(errors))))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="doa", description=__doc__)
    parser.add_argument("--trials", type=int, default=200, help="trials per measurement")
    args = parser.parse_args(argv)

    def table(title, head, rows):
        print(f"\n{title}\n{head:>12} " + " ".join(f"{m:>11}" for m in METHODS))
        for label, apart, kwargs in rows:
            cells = [resolved(m, apart, args.trials, **dict(kwargs)) for m in METHODS]
            print(f"{label:>12} " + " ".join(f"{c:>11.2f}" for c in cells))

    print(f"{ANTENNAS} antennas, {SNAPSHOTS} snapshots")
    table(
        "Two transmitters at 10 dB: fraction told apart",
        "apart",
        [(f"{a}°", a, {}) for a in (4, 6, 8, 12, 16, 20)],
    )
    same = {"coherent": True}
    table(
        "The same signal from two directions, 12 degrees apart",
        "",
        [("as heard", 12, same), ("smoothed", 12, {**same, "subarray": 6})],
    )
    print(
        f"\nUncalibrated phases: RMS error of one transmitter at 10 dB\n{'phase error':>12} {'degrees':>11}"
    )
    for error in (0, 2, 5, 10, 20):
        print(f"{f'{error}°':>12} {spread(10, args.trials, phase_error=error):>11.3f}")
    print(f"\nOne transmitter with MUSIC, RMS error in degrees\n{'SNR':>12} {'measured':>11} {'bound':>11}")
    for snr in (-10, -5, 0, 10, 20):
        limit = bound(10.1, snr, ANTENNAS, SNAPSHOTS)
        print(f"{f'{snr} dB':>12} {spread(snr, args.trials):>11.3f} {limit:>11.3f}")


if __name__ == "__main__":
    main()
