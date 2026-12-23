"""Where the satellites are, and positions on and around a turning Earth.

Positions are in metres in the frame fixed to the Earth, times in seconds of the GPS week.
The constellation is a made-up one of the same shape as GPS: 24 circular orbits, four in
each of six planes.
"""

from __future__ import annotations

import numpy as np

LIGHT = 299_792_458.0
MU = 3.986005e14  # the Earth's gravity, m^3/s^2 (IS-GPS-200)
TURN = 7.2921151467e-5  # the Earth's rotation, rad/s
RADIUS = 26_560e3  # of the orbits
TILT = np.radians(55)
# WGS 84
EQUATOR = 6_378_137.0
FLATTENING = 1 / 298.257223563
ECCENTRICITY2 = FLATTENING * (2 - FLATTENING)


def satellite(prn: int, t):
    """Position of satellite 1 to 24 at times t, shape (..., 3)."""
    plane, slot = divmod(prn - 1, 4)
    node = np.radians(60 * plane) - TURN * np.asarray(t, dtype=float)
    along = np.radians(90 * slot + 15 * plane) + np.sqrt(MU / RADIUS**3) * np.asarray(t, dtype=float)
    x, y = np.cos(along), np.sin(along) * np.cos(TILT)
    return RADIUS * np.stack(
        [
            x * np.cos(node) - y * np.sin(node),
            x * np.sin(node) + y * np.cos(node),
            np.sin(along) * np.sin(TILT),
        ],
        axis=-1,
    )


def seen_from(position, receiver):
    """A satellite's position when it sent, in the frame of the moment the signal arrives.

    The Earth turns during the 70 ms or so of flight, by some 100 m at the satellite.
    """
    angle = TURN * np.linalg.norm(position - receiver, axis=-1) / LIGHT
    x, y, z = np.moveaxis(position, -1, 0)
    return np.stack(
        [x * np.cos(angle) + y * np.sin(angle), y * np.cos(angle) - x * np.sin(angle), z], axis=-1
    )


def ecef(latitude: float, longitude: float, height: float = 0.0):
    """Degrees and metres above the ellipsoid to Earth-fixed x, y, z."""
    lat, lon = np.radians(latitude), np.radians(longitude)
    n = EQUATOR / np.sqrt(1 - ECCENTRICITY2 * np.sin(lat) ** 2)
    return np.array(
        [
            (n + height) * np.cos(lat) * np.cos(lon),
            (n + height) * np.cos(lat) * np.sin(lon),
            (n * (1 - ECCENTRICITY2) + height) * np.sin(lat),
        ]
    )


def geodetic(position):
    """Earth-fixed x, y, z to latitude and longitude in degrees and height in metres."""
    x, y, z = position
    across = np.hypot(x, y)
    lat = np.arctan2(z, across * (1 - ECCENTRICITY2))
    for _ in range(5):
        n = EQUATOR / np.sqrt(1 - ECCENTRICITY2 * np.sin(lat) ** 2)
        height = across / np.cos(lat) - n
        lat = np.arctan2(z, across * (1 - ECCENTRICITY2 * n / (n + height)))
    return float(np.degrees(lat)), float(np.degrees(np.arctan2(y, x))), float(height)


def local(latitude: float, longitude: float):
    """Rows: the east, north and up directions at a place."""
    lat, lon = np.radians(latitude), np.radians(longitude)
    return np.array(
        [
            [-np.sin(lon), np.cos(lon), 0],
            [-np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)],
            [np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)],
        ]
    )


def look(position, latitude: float, longitude: float):
    """Elevation and azimuth in degrees of a point, from a place on the ground."""
    east, north, up = local(latitude, longitude) @ (position - ecef(latitude, longitude))
    elevation = np.degrees(np.arctan2(up, np.hypot(east, north)))
    return float(elevation), float(np.degrees(np.arctan2(east, north)) % 360)
