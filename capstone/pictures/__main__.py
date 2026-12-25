"""Measure the picture links: python -m pictures.

With the name of a recording of IQ samples (complex 32-bit floats), decode it to PNG files:
python -m pictures apt FILE --rate 100000, or python -m pictures sstv FILE --rate 192000.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from pictures import apt, radio, sstv
from pictures.card import png
from pictures.demo import run


def decode(kind: str, samples, rate: int, out: Path):
    if kind == "apt":
        picture, sure = apt.decode(samples, rate, max(rate // 50_000, 1))
        (out / "apt.png").write_bytes(png(picture))
        print(f"apt.png: {len(picture)} lines, {np.mean(sure > 0.5):.0%} with a clear sync")
        return
    step = max(rate // 24_000, 1)
    audio = radio.fm_demodulate(samples, rate, 8000, step) / 5000
    for i, (seconds, mode, picture, syncs) in enumerate(sstv.decode(audio, rate / step)):
        (out / f"sstv{i}.png").write_bytes(png(picture))
        print(f"sstv{i}.png: {mode.name} from {seconds:.1f} s, {syncs:.0%} of sync pulses heard")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pictures", description=__doc__)
    parser.add_argument("kind", nargs="?", choices=("apt", "sstv"))
    parser.add_argument("file", nargs="?")
    parser.add_argument("--rate", type=int, help="samples a second in the file")
    parser.add_argument("--out", type=Path, default=Path("."), help="folder for the pictures")
    args = parser.parse_args(argv)
    if args.kind:
        if not args.file or not args.rate:
            parser.error("decoding needs a file and --rate")
        if args.rate <= 0:
            parser.error("--rate must be positive")
        try:
            samples = np.memmap(args.file, np.complex64, mode="r")
            args.out.mkdir(parents=True, exist_ok=True)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        return decode(args.kind, samples, args.rate, args.out)
    for mode in ("sstv", "apt"):
        print(f"{mode}: average error of a pixel, of 255, against the carrier over noise")
        for db in (6, 9, 12, 15, 20, 30):
            facts = dict(run(mode, snr_db=db)["facts"])
            print(f"{db:>3} dB  {facts.get('Average error of a pixel', 'no picture')}")


if __name__ == "__main__":
    main()
