"""Send a file as sound: python -m acoustic send, receive or demo."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from acoustic.link import ask, hear, hear_request, play
from acoustic.passband import FS
from acoustic.room import room


def write_wav(path, audio):
    wavfile.write(path, FS, np.round(np.clip(audio, -1, 1) * 32767).astype(np.int16))


def read_wav(path):
    """Samples of the first channel, between -1 and 1, at FS."""
    rate, audio = wavfile.read(path)
    if audio.ndim > 1:
        audio = audio[:, 0]
    if audio.dtype.kind == "u":
        audio = audio.astype(float) - 128
    audio = audio.astype(float)
    peak = np.max(np.abs(audio), initial=0.0)
    audio = audio / peak if peak else audio
    return resample_poly(audio, FS, rate) if rate != FS else audio


def main(argv=None):
    parser = argparse.ArgumentParser(prog="acoustic", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    send = commands.add_parser("send", help="write a WAV file that carries a file")
    send.add_argument("file", type=Path)
    send.add_argument("wav", type=Path)
    send.add_argument("--repeat", type=int, default=1, help="times to send it")
    send.add_argument("--answer", type=Path, help="a recording of a request: send only what it names")
    receive = commands.add_parser("receive", help="recover the file from WAV recordings")
    receive.add_argument("wav", type=Path, nargs="+", help="recordings, the first transmission first")
    receive.add_argument("file", type=Path)
    receive.add_argument("--ask", type=Path, help="if packets are missing, write a request for them here")
    demo = commands.add_parser("demo", help="send some text through a simulated room")
    demo.add_argument("--snr", type=float, default=25.0, help="dB")
    demo.add_argument("--reverb", type=float, default=0.004, help="seconds")
    demo.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    def load(reader, path):
        try:
            return reader(path)
        except (OSError, ValueError) as error:
            parser.error(f"{path}: {error}")

    if args.command == "send":
        only, version = None, 0
        if args.answer:
            named = hear_request(load(read_wav, args.answer))
            if named is None:
                print("failed: no request was readable", file=sys.stderr)
                return 1
            only, version = named[0] or None, named[1]  # naming nothing asks for it all
        data = load(Path.read_bytes, args.file)
        try:
            audio = play(data, args.repeat, only, version)
        except ValueError as error:  # too long to number its packets
            parser.error(str(error))
        write_wav(args.wav, audio)
        print(f"{args.wav}: {len(audio) / FS:.1f} s of audio")
        return 0

    if args.command == "receive":
        got = None
        for path in args.wav:
            got = hear(load(read_wav, path), got)
    else:
        text = b"Waves carry this sentence across a simulated room. " * 8
        sent = play(text)
        audio = room(sent, np.random.default_rng(args.seed), args.snr, args.reverb)
        print(f"sent {len(text)} bytes in {len(sent) / FS:.1f} s of audio")
        got = hear(audio)

    if got.data is None:
        lost = f"packets {got.missing} of {got.total}" if got.total else "no packet was readable"
        print(f"failed: {lost}", file=sys.stderr)
        if args.command == "receive" and args.ask:
            write_wav(args.ask, ask(got.missing, got.turn + 1))
            print(f"{args.ask}: play this to the sender", file=sys.stderr)
        return 1
    if args.command == "receive":
        args.file.write_bytes(got.data)
    print(f"received {len(got.data)} bytes in {got.total} packets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
