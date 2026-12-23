"""Print the modem's error rates beside theory: python -m ofdm."""

from __future__ import annotations

import argparse

import numpy as np
from channel import exponential_profile
from stage11_digital_modulation.signals import ber_bpsk, ber_bpsk_rayleigh

from ofdm.experiments import MULTIPATH, bit_error_rate
from ofdm.modem import Config


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ofdm", description=__doc__)
    parser.add_argument("--frames", type=int, default=200, help="frames per measurement")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    def ber(config, ebn0_db, **channel):
        rng = np.random.default_rng(args.seed)
        return bit_error_rate(config, ebn0_db, rng, frames=args.frames, **channel)

    plain, coded = Config(coded=False), Config()

    print("QPSK, known channel: the measurements should follow theory")
    print(f"{'Eb/N0':>6} {'AWGN':>9} {'theory':>9} {'Rayleigh':>9} {'theory':>9}")
    for db in (0, 4, 8):
        linear = 10 ** (db / 10)
        awgn = ber(plain, db, fading=False, genie=True)
        faded = ber(plain, db, powers=MULTIPATH, genie=True)
        print(f"{db:>4} dB {awgn:9.2e} {ber_bpsk(linear):9.2e} {faded:9.2e} {ber_bpsk_rayleigh(linear):9.2e}")

    print("\nQPSK, whole receiver: multipath, carrier offset 0.3 of a subcarrier")
    print(f"{'Eb/N0':>6} {'uncoded':>9} {'coded':>9}")
    for db in (10, 20, 30):
        real = dict(powers=MULTIPATH, cfo=0.3, delay=40)
        print(f"{db:>4} dB {ber(plain, db, **real):9.2e} {ber(coded, db, **real):9.2e}")

    print("\n16-QAM, no noise to speak of: the prefix against a 12-sample channel")
    print(f"{'prefix':>6} {'BER':>9}")
    for cp in (0, 4, 8, 16):
        config = Config(bits_per_symbol=4, coded=False, cp=cp, advance=0)
        long = exponential_profile(12, 6.0)
        print(f"{cp:>6} {ber(config, 60, powers=long, genie=True):9.2e}")

    print("\nQPSK coded, 25 dB: a channel that changes during the frame")
    print(f"{'Doppler, cycles per frame':>26} {'BER':>9}")
    length = coded.frame_length(960)
    for turns in (0.01, 0.1, 0.5, 1.0):
        print(f"{turns:>26} {ber(coded, 25, powers=MULTIPATH, doppler=turns / length):9.2e}")


if __name__ == "__main__":
    main()
