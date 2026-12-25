"""AIS messages (ITU-R M.1371): the frame that carries them and the fields inside."""

from __future__ import annotations

import numpy as np

FLAG = "01111110"


# ANCHOR: check
def crc(data: bytes) -> int:
    """The 16-bit check of HDLC: x^16 + x^12 + x^5 + 1, bits taken lowest first."""
    register = 0xFFFF
    for byte in data:
        register ^= byte
        for _ in range(8):
            register = (register >> 1) ^ (0x8408 if register & 1 else 0)
    return register ^ 0xFFFF


# ANCHOR_END: check


# ANCHOR: frame
def stuff(bits: str) -> str:
    """A 0 after every five 1s, so that the flag's six cannot turn up inside."""
    out, ones = [], 0
    for bit in bits:
        out.append(bit)
        ones = ones + 1 if bit == "1" else 0
        if ones == 5:
            out.append("0")
            ones = 0
    return "".join(out)


def frame(payload: bytes) -> str:
    """The bits on the air, before line coding: training, flag, stuffed data and check, flag."""
    body = payload + crc(payload).to_bytes(2, "little")
    bits = "".join(f"{byte:08b}"[::-1] for byte in body)
    return "01" * 12 + FLAG + stuff(bits) + FLAG


def unframe(bits: str) -> bytes | None:
    """The payload of what lay between two flags, if it holds together."""
    bits = bits.replace("111110", "11111")
    if len(bits) % 8 or not 7 * 8 <= len(bits) <= 128 * 8:
        return None
    body = bytes(int(bits[i : i + 8][::-1], 2) for i in range(0, len(bits), 8))
    payload, check = body[:-2], int.from_bytes(body[-2:], "little")
    return payload if crc(payload) == check else None


# ANCHOR_END: frame


# The six-bit alphabet of names.
ALPHABET = "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_ !\"#$%&'()*+,-./0123456789:;<=>?"

# For each message type: name, first bit and length of each field that is read.
_POSITION_A = {"speed": (50, 10), "longitude": (61, 28), "latitude": (89, 27), "course": (116, 12)}
_POSITION_B = {"speed": (46, 10), "longitude": (57, 28), "latitude": (85, 27), "course": (112, 12)}
_FIELDS = {
    1: _POSITION_A,
    2: _POSITION_A,
    3: _POSITION_A,
    4: {"longitude": (79, 28), "latitude": (107, 27)},
    18: _POSITION_B,
    19: _POSITION_B | {"name": (143, 120)},
    21: {"name": (43, 120), "longitude": (164, 28), "latitude": (192, 27)},
}


def _text(bits: str) -> str:
    letters = "".join(ALPHABET[int(bits[i : i + 6], 2)] for i in range(0, len(bits) - 5, 6))
    return letters.split("@")[0].strip()


def _number(bits: str, signed: bool = False) -> int:
    value = int(bits, 2)
    return value - (1 << len(bits)) if signed and bits[0] == "1" else value


# ANCHOR: parse
def parse(payload: bytes) -> dict:
    """What a message says: always its type and sender, and more for the types read here."""
    bits = "".join(f"{byte:08b}" for byte in payload)
    said = {"type": _number(bits[:6]), "mmsi": _number(bits[8:38])}
    fields = dict(_FIELDS.get(said["type"], {}))
    if said["type"] == 5:
        fields = {"name": (112, 120)}
    if said["type"] == 24:  # two parts, and only the first holds the name
        fields = {"name": (40, 120)} if bits[38:40] == "00" else {}
    for key, (first, length) in fields.items():
        piece = bits[first : first + length]
        if len(piece) < length:
            continue
        if key == "name":
            said[key] = _text(piece)
        elif key in ("longitude", "latitude"):  # in ten-thousandths of a minute
            degrees = _number(piece, signed=True) / 600_000
            if abs(degrees) <= (180 if key == "longitude" else 90):  # past that means unknown
                said[key] = degrees
        elif _number(piece) < (1023 if key == "speed" else 3600):
            said[key] = _number(piece) / 10  # knots, degrees
    return said


# ANCHOR_END: parse


def position_report(mmsi: int, latitude: float, longitude: float, speed: float, course: float) -> bytes:
    """A class A position report (type 1), 168 bits."""
    values = [(1, 6), (0, 2), (mmsi, 30), (0, 4), (128, 8), (round(speed * 10), 10), (0, 1)]
    values += [(round(longitude * 600_000), 28), (round(latitude * 600_000), 27)]
    values += [(round(course * 10) % 3600, 12), (511, 9), (60, 6), (0, 25)]
    bits = "".join(f"{value % (1 << width):0{width}b}" for value, width in values)
    return np.packbits([int(b) for b in bits]).tobytes()


def static_report(mmsi: int, name: str) -> bytes:
    """A class B static report, part A (type 24): the ship's name."""
    values = [(24, 6), (0, 2), (mmsi, 30), (0, 2)]
    values += [(ALPHABET.index(letter), 6) for letter in name.upper()[:20].ljust(20, "@")]
    bits = "".join(f"{value:0{width}b}" for value, width in values)
    return np.packbits([int(b) for b in bits]).tobytes()
