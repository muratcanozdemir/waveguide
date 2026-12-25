"""Read FT8 from a WAV file, make one, or measure the decoder: python -m ft8."""

from __future__ import annotations

import argparse
import wave

import numpy as np

from ft8.decoder import decode
from ft8.radio import FS
from ft8.sky import slot


def read(path):
    """A 12 kHz, 16-bit, mono recording, as WSJT-X saves them."""
    with wave.open(str(path)) as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (FS, 1, 2):
            raise ValueError("need a 12 kHz, 16-bit, mono WAV file")
        return np.frombuffer(audio.readframes(audio.getnframes()), "<i2") / 32768


def write(path, audio):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(FS)
        out.writeframes((audio / np.max(np.abs(audio)) * 30000).astype("<i2").tobytes())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ft8", description=__doc__)
    parser.add_argument("wav", nargs="?", help="a recording to read")
    parser.add_argument("--send", metavar="TEXT", help="write this message to the WAV file instead")
    parser.add_argument("--trials", type=int, default=50, help="slots per measurement")
    parser.add_argument(
        "--ordered", type=int, default=0, choices=(0, 1, 2), help="also search near words that do not check"
    )
    args = parser.parse_args(argv)

    if args.send:
        if not args.wav:
            parser.error("say which WAV file to write")
        try:
            write(args.wav, slot([(args.send.upper(), 1500.0, 0.0, 0.0)], 30, np.random.default_rng(0)))
        except (OSError, ValueError) as error:  # no such folder, or a text that does not fit
            parser.error(str(error))
    elif args.wav:
        try:
            audio = read(args.wav)
        except (OSError, EOFError, ValueError, wave.Error) as error:
            parser.error(f"{args.wav}: {error}")
        for d in decode(audio, ordered=args.ordered):
            print(f"{d.snr:+4.0f} dB {d.offset:+5.1f} s {d.frequency:6.0f} Hz  {d.text}")
    else:
        ways = {
            "one look": dict(closer=False),
            "second look": {},
            "ordered 2": dict(ordered=2),
        }
        print("One station: fraction of slots read")
        print(f"{'SNR in 2500 Hz':>15}" + "".join(f"{name:>13}" for name in ways))
        for db in (-16, -18, -19, -20, -21, -22):
            good = dict.fromkeys(ways, 0)
            for seed in range(args.trials):
                rng = np.random.default_rng(seed)
                at = (float(rng.uniform(300, 2700)), float(rng.uniform(-0.3, 0.8)))
                audio = slot([("CQ Q1ABC JO21", *at, 0.0)], db, rng)
                for name, way in ways.items():
                    good[name] += any(d.text == "CQ Q1ABC JO21" for d in decode(audio, 1, **way))
            print(f"{db:>12} dB" + "".join(f"{n / args.trials:13.2f}" for n in good.values()))


if __name__ == "__main__":
    main()
