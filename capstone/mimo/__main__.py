"""Compare antenna arrangements: python -m mimo."""

from __future__ import annotations

import argparse

import numpy as np
from stage11_digital_modulation.signals import ber_bpsk_rayleigh
from stage16_mimo_cellular.signals import ber_bpsk_mrc, ergodic_mimo_capacity

from mimo.experiments import error_rates
from mimo.modem import Config


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mimo", description=__doc__)
    parser.add_argument("--frames", type=int, default=300, help="frames per measurement")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    def run(db, genie=False, **settings):
        rng = np.random.default_rng(args.seed)
        return error_rates(Config(**settings), db, rng, frames=args.frames, genie=genie)

    print("Uncoded QPSK, known channel, 10 dB Eb/N0: measured and predicted BER")
    print(f"{'arrangement':<22} {'measured':>9} {'theory':>9}")
    ebn0 = 10.0
    for name, settings, theory in (
        ("1x1", dict(), ber_bpsk_rayleigh(ebn0)),
        ("1x2 MRC", dict(rx=2), ber_bpsk_mrc(ebn0, 2)),
        ("2x1 Alamouti", dict(mode="alamouti", tx=2), ber_bpsk_mrc(ebn0 / 2, 2)),
        ("2x2 Alamouti", dict(mode="alamouti", tx=2, rx=2), ber_bpsk_mrc(ebn0 / 2, 4)),
        ("2x2 multiplexing ZF", dict(tx=2, rx=2), ber_bpsk_rayleigh(ebn0)),
        ("2x4 multiplexing ZF", dict(tx=2, rx=4), ber_bpsk_mrc(ebn0, 3)),
    ):
        measured = run(10, genie=True, coded=False, **settings)[0]
        print(f"{name:<22} {measured:9.2e} {float(theory):9.2e}")

    print("\nFour bits per symbol time, coded, estimated channel: BER")
    print(
        f"{'Eb/N0':>6} {'1x2 16-QAM':>11} {'2x2 Alamouti 16-QAM':>20} {'2x2 QPSK ZF':>12} "
        f"{'2x2 QPSK MMSE':>14}"
    )
    for db in (4, 8, 12, 16):
        cells = [
            run(db, rx=2, bits_per_symbol=4)[0],
            run(db, mode="alamouti", tx=2, rx=2, bits_per_symbol=4)[0],
            run(db, tx=2, rx=2)[0],
            run(db, mode="mmse", tx=2, rx=2)[0],
        ]
        print(f"{db:>4} dB {cells[0]:11.2e} {cells[1]:20.2e} {cells[2]:12.2e} {cells[3]:14.2e}")

    print("\nAs many streams as antennas: coded 16-QAM, MMSE, 25 dB of SNR at each receiver")
    print(f"{'antennas':>8} {'sent':>6} {'frames lost':>12} {'delivered':>10} {'capacity':>9}")
    for n in (1, 2, 4):
        config = dict(mode="mmse", tx=n, rx=n, bits_per_symbol=4)
        # The SNR, not Eb/N0, is held: more streams share the same transmit power.
        db = 25 - 10 * np.log10(2 * n)
        lost = run(db, **config)[1]
        capacity = ergodic_mimo_capacity(n, n, 10**2.5, np.random.default_rng(args.seed))
        print(f"{n}x{n:<6} {2 * n:6.0f} {lost:12.2f} {2 * n * (1 - lost):10.2f} {capacity:9.1f}")


if __name__ == "__main__":
    main()
