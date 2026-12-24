"""Measure the voice call, or save what it sounds like: python -m voice."""

from __future__ import annotations

import argparse
import wave

import numpy as np

from voice.call import call, distortion
from voice.codecs import CODECS
from voice.speech import FS, speech


def save(path, samples):
    with wave.open(path, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(FS)
        out.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="voice", description=__doc__)
    parser.add_argument("--trials", type=int, default=5, help="calls per measurement")
    parser.add_argument("--seconds", type=float, default=6.0)
    parser.add_argument("--save", metavar="WAV", help="write one call over a bad line, and stop")
    args = parser.parse_args(argv)
    voice = speech(args.seconds)

    if args.save:
        save(args.save, call(voice, ebn0_db=8, loss=0.05, load=0.6).played)
        return

    def measure(**how):
        calls = [call(voice, seed=seed, **how) for seed in range(args.trials)]
        return (
            np.mean([distortion(voice, c.played) for c in calls]),
            np.mean([c.missing / c.packets for c in calls]),
            np.mean([c.mouth_to_ear for c in calls]),
        )

    print("Distortion of the spectrum, dB, with packets lost in bursts of 2")
    print(f"{'codec':>8} {'kbit/s':>7} {'none':>6} {'5 %':>12} {'15 %':>12}")
    print(f"{'':>8} {'':>7} {'':>6} {'silent repeat':>12} {'silent repeat':>12}")
    for name, kind in CODECS.items():
        cells = [f"{measure(codec=name)[0]:6.1f}"]
        for loss in (0.05, 0.15):
            pair = [measure(codec=name, loss=loss, conceal=c)[0] for c in ("silence", "repeat")]
            cells.append(f"{pair[0]:6.1f} {pair[1]:5.1f}")
        print(f"{name:>8} {kind.rate / 1000:7g} " + " ".join(cells))

    print("\nThe playout buffer, as other traffic fills the router: late packets and mouth to ear")
    print(f"{'load':>5} {'45 ms':>13} {'80 ms':>13} {'200 ms':>13} {'adaptive':>13}")
    for load in (0.3, 0.6, 0.8):
        cells = []
        for buffer in (0.045, 0.08, 0.2, None):
            _, missing, delay = measure(load=load, buffer=buffer)
            cells.append(f"{missing:4.0%} {1000 * delay:4.0f} ms")
        print(f"{load:>5.0%} " + " ".join(f"{c:>13}" for c in cells))

    print("\nThe radio hop: packets spoiled and distortion, with each code")
    print(f"{'Eb/N0':>6} {'convolutional':>15} {'LDPC':>13}")
    for db in (3, 4, 5, 6, 7):
        cells = []
        for code in ("conv", "ldpc"):
            dist, missing, _ = measure(ebn0_db=db, code=code)
            cells.append(f"{missing:5.1%} {dist:5.1f}")
        print(f"{db:>3} dB {cells[0]:>15} {cells[1]:>13}")

    print("\nA spare copy of each frame in the next packet: distortion")
    print(f"{'codec':>8} {'spare':>8} {'none':>6} {'5 %':>6} {'15 %':>6}")
    for name in CODECS:
        for spare in (None, "vocoder", "full"):
            cells = [measure(codec=name, spare=spare, loss=loss)[0] for loss in (0.0, 0.05, 0.15)]
            print(f"{name:>8} {spare or '-':>8} " + " ".join(f"{c:6.1f}" for c in cells))


if __name__ == "__main__":
    main()
