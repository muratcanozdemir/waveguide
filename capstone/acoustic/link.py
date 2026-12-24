"""A file to audio samples, and a recording back to the file."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from ofdm.modem import Config, N, preamble_metric, receive, transmit

from acoustic import packets
from acoustic.passband import UP, to_audio, to_baseband

# A room echoes for far longer than a radio channel: 32 samples at 6 kHz is 5.3 ms.
CONFIG = Config(bits_per_symbol=2, coded=True, cp=32, advance=6)
GAP = 300  # silent baseband samples between packets: 50 ms for echoes to die
SLACK = 2 * N  # baseband samples kept either side of a detected packet
# Clock errors to try, parts per million. A packet decodes within about 150 of the right one.
TRIALS = (0, 250, -250, 500, -500, 750, -750, 1000, -1000)
PROBES = 3  # packets tried at a clock error before it is given up


@dataclass
class Received:
    data: bytes | None  # the file, or None if any part is missing
    total: int  # packets the file was cut into (0 if none was readable)
    missing: list[int]  # numbers of the packets that never arrived whole
    parts: dict[int, bytes] = field(default_factory=dict)  # those that did, by number
    clock_ppm: float = 0.0  # the recorder's clock error that was corrected for


def _sound(frames):
    """Audio samples, at FS per second with peaks at +-0.9, with a silence around each frame."""
    silence = np.zeros(GAP)
    baseband = np.concatenate([part for f in frames for part in (silence, f)] + [silence])
    audio = to_audio(baseband)
    return 0.9 * audio / np.max(np.abs(audio))


def play(data: bytes, repeat: int = 1, only=None):
    """Audio samples that carry the data.

    repeat sends the whole file that many times; any one good copy of a packet will do. only
    names the packets to send, as a request for them does.
    """
    bits = packets.split(data)
    if only is not None:
        bits = [bits[n] for n in only if n < len(bits)]
    return _sound([transmit(b, CONFIG) for b in bits] * repeat)


def ask(missing):
    """Audio samples that ask for the packets with these numbers again."""
    return _sound([transmit(packets.request(missing), CONFIG)])


# ANCHOR: detect
def _detect(baseband, length: int, threshold: float = 0.5):
    """Where packets seem to start: peaks of the preamble metric, one per packet length."""
    metric, _ = preamble_metric(baseband, CONFIG, floor=0.02)
    starts = []
    while metric.max() > threshold:
        peak = int(np.argmax(metric))
        starts.append(max(peak - CONFIG.cp, 0))
        metric[max(peak - length, 0) : peak + length] = 0
    return sorted(starts)


def _windows(baseband):
    """A stretch of the recording around each place where a packet seems to start."""
    length = CONFIG.frame_length(packets.BITS)
    for start in _detect(baseband, length):
        window = baseband[max(start - SLACK, 0) : start + length + SLACK]
        if len(window) >= 2 * N:
            yield window


def _bits(window):
    return receive(window, packets.BITS, CONFIG).bits


# ANCHOR_END: detect


# ANCHOR: drift
def resample(audio, ppm: float):
    """Undo a recorder's clock error of ppm parts per million, by reading between its samples."""
    if not ppm:
        return audio
    at = np.arange(int(len(audio) * (1 + ppm * 1e-6))) / (1 + ppm * 1e-6)
    return np.interp(at, np.arange(len(audio)), audio)


def hear(audio, have: dict[int, bytes] | None = None, total: int = 0) -> Received:
    """Find every packet in a recording and put the file together from those that pass.

    The recording is read as it is, and then resampled for one clock error after another
    until nothing is missing: a packet's checksum says when the error is right. have and total
    carry what earlier recordings gave.
    """
    parts, clock = dict(have or {}), 0.0
    long_enough = len(audio) >= CONFIG.frame_length(packets.BITS) * UP // 2
    for ppm in TRIALS if long_enough else ():
        windows = list(_windows(to_baseband(resample(audio, ppm))))
        heard: list = []
        for i, window in enumerate(windows):
            if i == PROBES and not any(heard):
                break  # not this clock error
            heard.append(packets.parse(_bits(window)))
        new = [p for p in heard if p and p[0] not in parts]
        if new:
            clock = ppm
            total = new[0][1]
            parts.update({number: chunk for number, _, chunk in new})
        if total and len(parts) >= total:
            break
    missing = [n for n in range(total) if n not in parts]
    data = None if missing or not total else b"".join(parts[n] for n in range(total))
    return Received(data, total, missing, parts, clock)


def hear_request(audio) -> list[int] | None:
    """The packets that a recording of a request names, or None if none is found."""
    for ppm in TRIALS:
        for window in _windows(to_baseband(resample(audio, ppm))):
            if (named := packets.parse_request(_bits(window))) is not None:
                return named
    return None


# ANCHOR_END: drift


# ANCHOR: again
def converse(data: bytes, channel, rounds: int = 3, repeat: int = 1):
    """Send a file, and send again what the receiver asks for, up to so many times.

    channel turns the audio sent into what the other end records; it serves both ways.
    Returns what was received and the audio of every turn, sender and receiver alternating.
    """
    sent = [play(data, repeat)]
    got = hear(channel(sent[0]))
    for _ in range(rounds):
        if got.data is not None:
            break
        # With nothing heard at all there is nothing to name: the sender hears no request
        # and sends the whole file again.
        only = None
        if got.total:
            sent.append(ask(got.missing))
            only = hear_request(channel(sent[-1]))
        sent.append(play(data, repeat, only))
        got = hear(channel(sent[-1]), got.parts, got.total)
    return got, sent


# ANCHOR_END: again
