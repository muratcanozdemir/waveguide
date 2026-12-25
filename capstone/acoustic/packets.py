"""A file cut into packets of one size, each able to say which part it is and whether it is whole."""

from __future__ import annotations

import struct
import zlib

import numpy as np

PAYLOAD = 64  # bytes of the file in each packet
_HEADER = struct.Struct(">HHB")  # this packet's number, how many there are, bytes used
_CHECK = struct.Struct(">I")  # CRC-32 of the header and payload
BITS = 8 * (_HEADER.size + PAYLOAD + _CHECK.size)


# ANCHOR: packets
def split(data: bytes) -> list[np.ndarray]:
    """The bits of each packet. An empty file is one empty packet."""
    total = max(1, -(-len(data) // PAYLOAD))
    if total > 0xFFFF:
        raise ValueError(f"the file is too long: at most {0xFFFF * PAYLOAD} bytes")
    packets = []
    for number in range(total):
        chunk = data[number * PAYLOAD : (number + 1) * PAYLOAD]
        body = _HEADER.pack(number, total, len(chunk)) + chunk.ljust(PAYLOAD, b"\0")
        packet = np.frombuffer(body + _CHECK.pack(zlib.crc32(body)), np.uint8)
        packets.append(np.unpackbits(packet).astype(int))
    return packets


def parse(bits) -> tuple[int, int, bytes] | None:
    """(number, total, bytes) of a packet, or None if the checksum shows it is damaged."""
    packet = np.packbits(np.asarray(bits, dtype=np.uint8)).tobytes()
    body, check = packet[: -_CHECK.size], packet[-_CHECK.size :]
    if _CHECK.unpack(check)[0] != zlib.crc32(body):
        return None
    number, total, used = _HEADER.unpack(body[: _HEADER.size])
    if number >= total or used > PAYLOAD:
        return None
    return number, total, body[_HEADER.size : _HEADER.size + used]


# ANCHOR_END: packets


# ANCHOR: request
ASKED = PAYLOAD // 2  # numbers that one request can name


def request(missing, version: int = 1) -> np.ndarray:
    """The bits of a packet that asks for others again, in another version.

    It is told apart from the file's packets by saying that there are none.
    """
    named = list(missing)[:ASKED]
    body = _HEADER.pack(version, 0, len(named)) + struct.pack(f">{len(named)}H", *named).ljust(PAYLOAD, b"\0")
    packet = np.frombuffer(body + _CHECK.pack(zlib.crc32(body)), np.uint8)
    return np.unpackbits(packet).astype(int)


def parse_request(bits) -> tuple[list[int], int] | None:
    """The numbers a request names and the version it asks for, or None if not a request."""
    packet = np.packbits(np.asarray(bits, dtype=np.uint8)).tobytes()
    body, check = packet[: -_CHECK.size], packet[-_CHECK.size :]
    if _CHECK.unpack(check)[0] != zlib.crc32(body):
        return None
    version, total, used = _HEADER.unpack(body[: _HEADER.size])
    if total or used > ASKED:
        return None
    return list(struct.unpack(f">{used}H", body[_HEADER.size : _HEADER.size + 2 * used])), version


# ANCHOR_END: request
