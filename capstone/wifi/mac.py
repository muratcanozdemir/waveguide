"""Enough of the 802.11 MAC to say whether a frame arrived whole, and what it was."""

from __future__ import annotations

import zlib
from dataclasses import dataclass

BEACON = (0, 8)
BROADCAST = "ff:ff:ff:ff:ff:ff"


@dataclass(frozen=True)
class Frame:
    kind: str
    addresses: tuple[str, ...]  # receiver, transmitter, and a third
    network: str | None  # the name a beacon announces


_KINDS = {0: "management", 1: "control", 2: "data", 3: "extension"}
_SUBKINDS = {
    (0, 4): "probe request",
    (0, 5): "probe response",
    BEACON: "beacon",
    (1, 9): "block acknowledgement",
    (1, 11): "request to send",
    (1, 12): "clear to send",
    (1, 13): "acknowledgement",
    (2, 0): "data",
    (2, 8): "quality-of-service data",
}


def check(psdu: bytes) -> bool:
    """The last four bytes are the CRC-32 of the rest."""
    return len(psdu) > 4 and zlib.crc32(psdu[:-4]) == int.from_bytes(psdu[-4:], "little")


def seal(body: bytes) -> bytes:
    return body + zlib.crc32(body).to_bytes(4, "little")


def parse(psdu: bytes) -> Frame:
    """What a frame that passed check() says about itself."""
    body = psdu[:-4]
    kind, subkind = (body[0] >> 2) & 3, body[0] >> 4
    name = _SUBKINDS.get((kind, subkind), f"{_KINDS[kind]} {subkind}")
    count = 3 if len(body) >= 22 and kind != 1 else (len(body) - 4) // 6
    addresses = tuple(body[4 + 6 * i : 10 + 6 * i].hex(":") for i in range(min(count, 3)))
    network = None
    if (kind, subkind) in (BEACON, (0, 5)):
        # 24 bytes of header, 12 of fixed fields, then elements: a number, a length, that much.
        at = 36
        while at + 2 <= len(body):
            element, length = body[at], body[at + 1]
            if element == 0:
                network = body[at + 2 : at + 2 + length].decode("utf-8", "replace")
                break
            at += 2 + length
    return Frame(name, addresses, network)


def beacon(network: str, address: str, sequence: int = 0) -> bytes:
    """A beacon as an access point sends it, with the fewest elements."""
    source = bytes.fromhex(address.replace(":", ""))
    name = network.encode()[:32]
    header = (
        bytes([0x80, 0, 0, 0]) + bytes([255] * 6) + source + source + (sequence << 4).to_bytes(2, "little")
    )
    fixed = bytes(8) + (100).to_bytes(2, "little") + (1).to_bytes(2, "little")
    elements = bytes([0, len(name)]) + name + bytes([1, 1, 0x8C])
    return seal(header + fixed + elements)
