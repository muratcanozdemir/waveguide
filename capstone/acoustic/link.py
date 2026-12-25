"""A file to audio samples, and a recording back to the file."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from ofdm.modem import Config, N, preamble_metric, receive, transmit
from stage14_error_control.signals import viterbi_decode

from acoustic import packets
from acoustic.passband import UP, to_audio, to_baseband

# A room echoes for far longer than a radio channel: 32 samples at 6 kHz is 5.3 ms.
CONFIG = Config(bits_per_symbol=2, coded=True, cp=32, advance=6)
GAP = 300  # silent baseband samples between packets: 50 ms for echoes to die
SLACK = 2 * N  # baseband samples kept either side of a detected packet
# Clock errors to try, parts per million. A packet decodes within about 150 of the right one.
TRIALS = (0, 250, -250, 500, -500, 750, -750, 1000, -1000)
PROBES = 3  # packets tried at a clock error before it is given up
REQUESTS = 3  # copies of a request, each in a version of its own


@dataclass
class Received:
    data: bytes | None  # the file, or None if any part is missing
    total: int  # packets the file was cut into (0 if none was readable)
    missing: list[int]  # numbers of the packets that never arrived whole
    parts: dict[int, bytes] = field(default_factory=dict)  # those that did, by number
    clock_ppm: float = 0.0  # the recorder's clock error that was corrected for
    turn: int = 0  # which recording of the exchange this was, the first being 0
    # What was heard of the packets that did not pass, to add to the next copy.
    soft: dict[int, np.ndarray] = field(default_factory=dict)


def _sound(frames):
    """Audio samples, at FS per second with peaks at +-0.9, with a silence around each frame."""
    silence = np.zeros(GAP)
    baseband = np.concatenate([part for f in frames for part in (silence, f)] + [silence])
    audio = to_audio(baseband)
    return 0.9 * audio / np.max(np.abs(audio))


def play(data: bytes, repeat: int = 1, only=None, version: int = 0):
    """Audio samples that carry the data.

    repeat sends the whole file that many times; any one good copy of a packet will do. only
    names the packets to send and version the form to send them in, as a request does.
    """
    bits = packets.split(data)
    if only is not None:
        bits = [bits[n] for n in only if n < len(bits)]
    return _sound([transmit(b, CONFIG, version) for b in bits] * repeat)


def ask(missing, version: int = 1):
    """Audio samples that ask for the packets with these numbers again, in this version."""
    request = packets.request(missing, version)
    return _sound([transmit(request, CONFIG, copy) for copy in range(REQUESTS)])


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


def _heard(window, version: int = 0):
    return receive(window, packets.BITS, CONFIG, version=version)


# ANCHOR_END: detect


# ANCHOR: combine
def _layout(count: int, asked: list[int], total: int, turn: int):
    """Which packet each of count windows holds, and in which version, as far as known.

    An answer to a request holds the packets it named, in order. A whole file holds them all,
    in order, once or several times over; any other count leaves it unknown, as some packet
    was missed or imagined. Before anything has passed, not even how many there are is known,
    and each is called by its place in the recording.
    """
    if asked and count == len(asked):
        return asked, turn
    if total and count and count % total == 0:
        return list(range(total)) * (count // total), 0
    if not total:
        return list(range(count)), turn
    return None, 0


def _read(windows, asked, total, turn, soft, give_up: bool):
    """The packets that pass, alone or added to what was heard of them before.

    Returns them, and what was heard of each one that still does not pass.
    """
    numbers, version = _layout(len(windows), asked, total, turn)
    passed, kept = {}, dict(soft)
    for i, window in enumerate(windows):
        heard = _heard(window, version)
        packet = packets.parse(heard.bits)
        if packet is None and version:  # perhaps the request was not heard
            packet = packets.parse(_heard(window).bits)
        if numbers is not None and packet is None:
            number = numbers[i]
            kept[number] = heard.soft + kept.get(number, 0)
            packet = packets.parse(viterbi_decode(kept[number]))
        if packet:
            passed[packet[0]] = packet
        elif give_up and i + 1 == PROBES and not passed:
            break  # not this clock error
    return list(passed.values()), {n: s for n, s in kept.items() if n not in passed}


# ANCHOR_END: combine


# ANCHOR: drift
def resample(audio, ppm: float):
    """Undo a recorder's clock error of ppm parts per million, by reading between its samples."""
    if not ppm:
        return audio
    at = np.arange(int(len(audio) * (1 + ppm * 1e-6))) / (1 + ppm * 1e-6)
    return np.interp(at, np.arange(len(audio)), audio)


def hear(audio, before: Received | None = None) -> Received:
    """Find every packet in a recording and put the file together from those that pass.

    The recording is read as it is, and then resampled for one clock error after another
    until nothing is missing: a packet's checksum says when the error is right. before is
    what the earlier recordings of the same exchange gave.
    """
    parts = dict(before.parts) if before else {}
    total = before.total if before else 0
    turn = before.turn + 1 if before else 0
    asked = before.missing[: packets.ASKED] if before else []
    soft = before.soft if before else {}
    # The recorder is likely to be the one of last time.
    first = before.clock_ppm if before else 0.0
    clock, kept = first, None
    long_enough = len(audio) >= CONFIG.frame_length(packets.BITS) * UP // 2
    for ppm in sorted(TRIALS, key=lambda t: t != first) if long_enough else ():
        windows = list(_windows(to_baseband(resample(audio, ppm))))
        # The first clock error tried is read to the end, so as to keep all that was heard.
        heard, unread = _read(windows, asked, total, turn, soft, give_up=kept is not None)
        if kept is None:
            kept = unread  # until a packet shows which clock error is right
        new = [p for p in heard if p[0] not in parts]
        if new:
            clock, kept = ppm, unread
            total = new[0][1]
            parts.update({number: chunk for number, _, chunk in new})
        if total and len(parts) >= total:
            break
    missing = [n for n in range(total) if n not in parts]
    data = None if missing or not total else b"".join(parts[n] for n in range(total))
    unread = {n: s for n, s in (kept or soft).items() if n not in parts}
    return Received(data, total, missing, parts, clock, turn, unread)


def hear_request(audio) -> tuple[list[int], int] | None:
    """The packets that a recording of a request names and the version it asks for, if any.

    The request comes several times over. Each copy is tried alone and added to those before.
    """
    if len(audio) < CONFIG.frame_length(packets.BITS) * UP // 2:
        return None
    for ppm in TRIALS:
        total = 0
        for copy, window in enumerate(_windows(to_baseband(resample(audio, ppm)))):
            heard = _heard(window, copy % REQUESTS)
            total = total + heard.soft
            for bits in (heard.bits, viterbi_decode(total)):
                if (named := packets.parse_request(bits)) is not None:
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
        # With nothing passed there is nothing to name, and naming nothing asks for it all.
        sent.append(ask(got.missing, got.turn + 1))
        # A sender that hears no request sends the whole file as it did at first.
        named, version = hear_request(channel(sent[-1])) or ([], 0)
        sent.append(play(data, repeat, named or None, version))
        got = hear(channel(sent[-1]), got)
    return got, sent


# ANCHOR_END: again
