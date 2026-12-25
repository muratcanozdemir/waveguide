"""The 112 bits of an extended squitter (downlink format 17), made and read.

A message is 5 bits of format, 3 of capability, the aircraft's 24-bit address, 56 bits of
content and 24 check bits. The layouts are those of RTCA DO-260 and ICAO Annex 10.
"""

from __future__ import annotations

import numpy as np

BITS = 112
_GENERATOR = 0x1FFF409  # the 25 coefficients of the check polynomial
_LETTERS = "#ABCDEFGHIJKLMNOPQRSTUVWXYZ##### ###############0123456789######"
_ZONES = 15  # latitude zones between the equator and a pole, for CPR
_CPR = 1 << 17


def _field(bits, start: int, length: int) -> int:
    value = 0
    for bit in bits[start : start + length]:
        value = value << 1 | int(bit)
    return value


def _bits(value: int, length: int) -> list[int]:
    return [value >> i & 1 for i in range(length - 1, -1, -1)]


# ANCHOR: check
def remainder(bits) -> int:
    """What is left of the message after dividing by the generator: 0 if nothing is wrong."""
    value = 0
    for bit in bits:
        value = value << 1 | int(bit)
        if value >> 24:
            value ^= _GENERATOR
    return value


def _sealed(address: int, content: list[int]):
    """Format 17 around the content, with the check bits that make the remainder 0."""
    head = _bits(17, 5) + _bits(5, 3) + _bits(address, 24) + content
    return np.array(head + _bits(remainder(head + [0] * 24), 24))


# ANCHOR_END: check


def identification(address: int, callsign: str):
    text = callsign.upper().ljust(8)[:8]
    content = _bits(4, 5) + _bits(0, 3)
    for letter in text:
        content += _bits(_LETTERS.index(letter), 6)
    return _sealed(address, content)


def longitude_zones(latitude: float) -> int:
    """How many longitude zones CPR uses at a latitude: fewer towards the poles."""
    if abs(latitude) >= 87:
        return 2 if abs(latitude) == 87 else 1
    if latitude == 0:
        return 59
    ratio = (1 - np.cos(np.pi / (2 * _ZONES))) / np.cos(np.radians(latitude)) ** 2
    return int(2 * np.pi / np.arccos(1 - ratio))


# ANCHOR: cpr
def cpr_encode(latitude: float, longitude: float, odd: int) -> tuple[int, int]:
    """Compact position reporting: where within its zone, in 17 bits each way.

    Even and odd messages divide the globe into 60 and 59 latitude zones, so that a pair of
    them tells which zone it is.
    """
    zone = 360 / (4 * _ZONES - odd)
    y = int(np.floor(_CPR * (latitude % zone) / zone + 0.5))
    snapped = zone * (y / _CPR + np.floor(latitude / zone))
    width = 360 / max(longitude_zones(snapped) - odd, 1)
    x = int(np.floor(_CPR * (longitude % width) / width + 0.5))
    return y % _CPR, x % _CPR


def cpr_decode(even: tuple[int, int], odd: tuple[int, int], latest: int):
    """Latitude and longitude from an even and an odd report; latest says which came last.

    Returns None when the two fall where the number of longitude zones differs, or beyond a
    pole, which happens when they were not sent from nearly the same place.
    """
    (y0, x0), (y1, x1) = even, odd
    index = np.floor((59 * y0 - 60 * y1) / _CPR + 0.5)
    latitudes = [
        360 / 60 * (index % 60 + y0 / _CPR),
        360 / 59 * (index % 59 + y1 / _CPR),
    ]
    latitudes = [lat - 360 if lat >= 270 else lat for lat in latitudes]
    if any(abs(lat) > 90 for lat in latitudes):
        return None
    zones = longitude_zones(latitudes[0])
    if zones != longitude_zones(latitudes[1]):
        return None
    m = np.floor((x0 * (zones - 1) - x1 * zones) / _CPR + 0.5)
    count = max(zones - latest, 1)
    longitude = 360 / count * (m % count + (x1 if latest else x0) / _CPR)
    return float(latitudes[latest]), float(longitude - 360 if longitude >= 180 else longitude)


# ANCHOR_END: cpr


def position(address: int, latitude: float, longitude: float, altitude: int, odd: int):
    """An airborne position with barometric altitude in feet, in steps of 25."""
    steps = (altitude + 1000) // 25
    coded = (steps >> 4) << 5 | 1 << 4 | (steps & 0xF)
    y, x = cpr_encode(latitude, longitude, odd)
    content = _bits(11, 5) + _bits(0, 3) + _bits(coded, 12) + [0, odd] + _bits(y, 17) + _bits(x, 17)
    return _sealed(address, content)


def velocity(address: int, speed: float, track: float, climb: int):
    """Ground speed in knots, track in degrees from north and climb in feet a minute."""
    east = speed * np.sin(np.radians(track))
    north = speed * np.cos(np.radians(track))
    content = _bits(19, 5) + _bits(1, 3) + _bits(0, 5)
    for part in (east, north):
        content += [int(part < 0)] + _bits(int(round(abs(part))) + 1, 10)
    content += [1, int(climb < 0)] + _bits(int(round(abs(climb) / 64)) + 1, 9) + _bits(0, 10)
    return _sealed(address, content)


def read(bits) -> dict:
    """The address and whatever this decoder knows of the content."""
    out: dict = {"address": _field(bits, 8, 24)}
    content = bits[32:88]
    kind = _field(content, 0, 5)
    if 1 <= kind <= 4:
        letters = [_LETTERS[_field(content, 8 + 6 * i, 6)] for i in range(8)]
        out["callsign"] = "".join(letters).strip()
    elif 9 <= kind <= 18:
        coded = _field(content, 8, 12)
        if coded & 0x10:  # steps of 25 ft; the older 100 ft code is not read
            out["altitude"] = 25 * ((coded >> 5) << 4 | coded & 0xF) - 1000
        out["odd"] = int(content[21])
        out["cpr"] = (_field(content, 22, 17), _field(content, 39, 17))
    elif kind == 19 and _field(content, 5, 3) == 1:
        parts = []
        for start in (13, 24):
            size = _field(content, start + 1, 10) - 1
            parts.append(-size if content[start] else size)
        east, north = parts
        out["speed"] = float(np.hypot(east, north))
        out["track"] = float(np.degrees(np.arctan2(east, north)) % 360)
        climb = 64 * (_field(content, 37, 9) - 1)
        out["climb"] = -climb if content[36] else climb
    return out
