"""Turn each file into the samples its receiver expects, and run the receiver."""

from __future__ import annotations

import re

import numpy as np
from adsb.radio import receive as receive_adsb
from adsb.tracker import track
from ais.message import parse as parse_ais
from ais.radio import narrow
from ais.radio import receive as receive_ais
from fm.receiver import receive as receive_fm
from fm.station import IQ_RATE
from ft8.__main__ import read as read_wav
from ft8.decoder import decode as decode_ft8
from gps.acquisition import SAMPLE_RATE, acquire, contrast, excise
from passive import radar
from passive.__main__ import follow
from pictures import apt as apt_pictures
from pictures import sstv as sstv_pictures
from pictures.radio import fm_demodulate
from scipy.signal import resample_poly
from wifi.receiver import receive as receive_wifi

AMERICAN_EMPHASIS = 75e-6  # seconds
GPS_SPREAD = 15_000  # Hz: the radio's own error adds to the Doppler shift
GPS_SKIP = 4000  # samples at the start, while the radio was still settling
CONTRAST = 2.5  # a satellite's peak stands this far above every other


# ANCHOR: load
def load_fm(path):
    """complex64 at 250,000 samples a second, brought to the receiver's 912,000."""
    return resample_poly(np.fromfile(path, np.complex64), IQ_RATE // 2000, 250_000 // 2000)


def load_adsb(path):
    """Unsigned bytes, I then Q, at 2 million samples a second, brought to 4 million."""
    raw = np.fromfile(path, np.uint8).astype(float) - 127.4
    return resample_poly(raw[::2] + 1j * raw[1::2], 2, 1)


def load_gps(path, start: float = 0.0):
    """16-bit integers, I then Q, at 4 million samples a second, brought to 2.046 million.

    A tenth of a second from start seconds into the file.
    """
    first = GPS_SKIP + int(start * 4_000_000)
    raw = np.fromfile(path, np.int16, count=2 * 400_000, offset=4 * first).astype(float)
    samples = excise(raw[::2] + 1j * raw[1::2])
    samples = resample_poly(samples, int(SAMPLE_RATE) // 2000, 4_000_000 // 2000)
    return samples / np.sqrt(np.mean(np.abs(samples) ** 2))


# ANCHOR_END: load


def fm(path):
    return receive_fm(load_fm(path), AMERICAN_EMPHASIS)


def adsb(path):
    """The messages found, and what each aircraft said."""
    found = receive_adsb(load_adsb(path))
    return found, track(bits for _, bits, _ in found)


# ANCHOR: gps
def gps(path, start: float = 0.0, coherent: int = 4, looks: int = 10):
    """The satellites whose peak stands out, with their contrast."""
    searches = acquire(load_gps(path, start), coherent, looks, spread=GPS_SPREAD)
    scored = [(search, contrast(search)) for search in searches]
    return [(search, value) for search, value in scored if value > CONTRAST]


# ANCHOR_END: gps


def _without_hashes(text: str) -> str:
    """A call sent as a hash shows as <...> or by name, depending on what was heard before."""
    return re.sub(r"<[^>]*>", "<>", text)


def ft8(wav, listing):
    """What is decoded, and which of WSJT-X's messages are among it."""
    decodes = decode_ft8(read_wav(wav))
    reference = set()
    for line in listing.read_text(encoding="utf-8").splitlines():
        if "~" in line:  # after it the message, and sometimes a country some spaces on
            reference.add(_without_hashes(re.split(r"\s{2,}", line.split("~")[1].strip())[0]))
    return decodes, reference, reference & {_without_hashes(d.text) for d in decodes}


def captured(path) -> list[bytes]:
    """The frames of a packet capture with radiotap headers, which are left off."""
    data = path.read_bytes()
    order = "little" if data[0] == 0xD4 else "big"
    frames, at = [], 24
    while at < len(data):
        length = int.from_bytes(data[at + 8 : at + 12], order)
        packet = data[at + 16 : at + 16 + length]
        frames.append(packet[int.from_bytes(packet[2:4], "little") :])
        at += 16 + length
    return frames


# ANCHOR: wifi
def wifi(path):
    """16-bit integers, I then Q, at 20 million samples a second, which is what the receiver wants."""
    raw = np.fromfile(path, np.int16).astype(float)
    return receive_wifi(raw[::2] + 1j * raw[1::2])


# ANCHOR_END: wifi


# ANCHOR: ais
def ais(path):
    """What the ships said: 16-bit integers, I then Q, at 240,000 samples a second.

    Kept to the channel and to 48,000 a second, ten seconds at a time to spare the memory.
    """
    raw = np.memmap(path, np.int16, mode="r")
    step = 2 * 2_400_000
    samples = np.concatenate(
        [
            narrow(raw[i : i + step].astype(np.float32).view(np.complex64), 5, rate=240_000)
            for i in range(0, len(raw), step)
        ]
    )
    return [(seconds, parse_ais(payload)) for seconds, payload in receive_ais(samples)]


# ANCHOR_END: ais


# ANCHOR: pictures
def apt(path):
    """The weather picture and how sure each line's sync is: complex floats at 100,000 a second."""
    return apt_pictures.decode(np.memmap(path, np.complex64, mode="r"), 100_000, 2)


def sstv(path):
    """The pictures the space station announced: complex floats at 192,000 a second."""
    audio = fm_demodulate(np.memmap(path, np.complex64, mode="r"), 192_000, 8000, 8)
    return sstv_pictures.decode(audio / 5000, 24_000)


# ANCHOR_END: pictures


# ANCHOR: passive
def passive(surveillance, reference):
    """The echoes that move, and the two measures of each one's speed.

    509 MHz at 2.048 million samples a second: each sample of delay is 146 m of extra path.
    """
    _, found, _ = follow(str(surveillance), str(reference), 2_048_000, 509e6)
    return [(track, *radar.motion(track, 4.0, 2_048_000, 509e6)) for track in found]


# ANCHOR_END: passive
