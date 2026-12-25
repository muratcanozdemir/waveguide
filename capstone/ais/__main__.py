"""Measure the AIS receiver: python -m ais."""

from __future__ import annotations

import argparse

import numpy as np

from ais import air, message
from ais.radio import receive


def read_fraction(snr_db: float, messages: int, offset: float = 800.0) -> float:
    rng = np.random.default_rng(0)
    sent = [
        message.position_report(s.mmsi, s.latitude, s.longitude, s.speed, s.course)
        for _ in range(messages // 5)
        for s in air.fleet(5, rng)
    ]
    found = {payload for _, payload in receive(air.listen(sent, snr_db, rng, offset))}
    return sum(payload in found for payload in sent) / len(sent)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ais", description=__doc__)
    parser.add_argument("--messages", type=int, default=200, help="messages per measurement")
    args = parser.parse_args(argv)
    print("Fraction of position reports read")
    print(f"{'SNR':>6} {'read':>6}")
    for db in (4, 6, 8, 10, 12, 14):
        print(f"{db:>3} dB {read_fraction(db, args.messages):6.2f}")


if __name__ == "__main__":
    main()
