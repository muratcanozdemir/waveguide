"""A file to audio samples, and a recording back to the file."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from ofdm.modem import Config, N, preamble_metric, receive, transmit

from acoustic import packets
from acoustic.passband import UP, to_audio, to_baseband

# A room echoes for far longer than a radio channel: 32 samples at 6 kHz is 5.3 ms.
CONFIG = Config(bits_per_symbol=2, coded=True, cp=32, advance=6)
GAP = 300  # silent baseband samples between packets: 50 ms for echoes to die
SLACK = 2 * N  # baseband samples kept either side of a detected packet


@dataclass
class Received:
    data: bytes | None  # the file, or None if any part is missing
    total: int  # packets the file was cut into (0 if none was readable)
    missing: list[int]  # numbers of the packets that never arrived whole


def play(data: bytes, repeat: int = 1):
    """Audio samples, at FS per second with peaks at +-0.9, that carry the data.

    repeat sends the whole file that many times; any one good copy of a packet will do.
    """
    frames = [transmit(bits, CONFIG) for bits in packets.split(data)]
    silence = np.zeros(GAP)
    baseband = np.concatenate([part for _ in range(repeat) for f in frames for part in (silence, f)])
    audio = to_audio(np.concatenate([baseband, silence]))
    return 0.9 * audio / np.max(np.abs(audio))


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


def hear(audio) -> Received:
    """Find every packet in a recording and put the file together from those that pass."""
    length = CONFIG.frame_length(packets.BITS)
    parts: dict[int, bytes] = {}
    total = 0
    if len(audio) >= length * UP // 2:
        baseband = to_baseband(audio)
        for start in _detect(baseband, length):
            window = baseband[max(start - SLACK, 0) : start + length + SLACK]
            if len(window) < 2 * N:
                continue
            packet = packets.parse(receive(window, packets.BITS, CONFIG).bits)
            if packet:
                number, total, chunk = packet
                parts[number] = chunk
    missing = [n for n in range(total) if n not in parts]
    data = None if missing or not total else b"".join(parts[n] for n in range(total))
    return Received(data, total, missing)


# ANCHOR_END: detect
