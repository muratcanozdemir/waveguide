"""Bytes in, bytes out: a frame that says how long it is, and whether it arrived whole.

After the preamble and training symbol comes a header of its own, the length and a check on
it in BPSK, and then the data with a check sequence, at whatever rate the link uses.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np
from stage15_link_reliability.signals import crc_append, crc_ok

from ofdm.modem import Config, N, detect, receive, synchronise, transmit

LONGEST = 2047  # bytes


def _header_config(config: Config) -> Config:
    return Config(1, True, config.cp, config.advance)


def _header_bits(length: int):
    # The check is sent inverted, so that a word of zeros does not check.
    bits = crc_append([length >> i & 1 for i in range(15, -1, -1)])
    bits[16:] = [1 - b for b in bits[16:]]
    return np.array(bits, int)


HEADER = 32  # bits


@dataclass
class Packet:
    data: bytes
    ok: bool  # the data's check sequence matched
    start: int  # sample where the frame began


# ANCHOR: packet
def send(data: bytes, config: Config | None = None):
    """The samples of one frame that carries data."""
    config = config or Config()
    if len(data) > LONGEST:
        raise ValueError(f"a frame holds at most {LONGEST} bytes")
    head = transmit(_header_bits(len(data)), _header_config(config))
    checked = data + zlib.crc32(data).to_bytes(4, "big")
    body = transmit(np.unpackbits(np.frombuffer(checked, np.uint8)), config)
    # One preamble and one training symbol serve both: drop the body's.
    return np.concatenate([head, body[2 * (N + config.cp) :]])


def listen(samples, config: Config | None = None) -> Packet | None:
    """The packet in the samples, or None if there is no frame or its header is unreadable."""
    config = config or Config()
    r = np.asarray(samples, dtype=complex)
    if detect(r, config) is None:
        return None
    start, cfo = synchronise(r, config)
    early = max(start - config.advance, 0)
    r = r[early:] * np.exp(-2j * np.pi * cfo / N * np.arange(len(r) - early))

    head = _header_config(config)
    bits = [int(b) for b in receive(r, HEADER, head, start=0).bits]
    bits[16:] = [1 - b for b in bits[16:]]
    length = int("".join(map(str, bits[:16])), 2)
    if not crc_ok(bits) or length > LONGEST:
        return None
    # The training symbol, then the body, as the receiver expects a frame.
    step = N + config.cp
    body = np.concatenate([r[: 2 * step], r[head.frame_length(HEADER) :]])
    got = receive(body, 8 * (length + 4), config, start=0).bits
    checked = np.packbits(np.asarray(got, np.uint8)).tobytes()
    data, check = checked[:-4], checked[-4:]
    return Packet(data, zlib.crc32(data).to_bytes(4, "big") == check, start)


# ANCHOR_END: packet
