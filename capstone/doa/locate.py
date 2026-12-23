"""From bearings taken at several places to where the transmitters are."""

from __future__ import annotations

from itertools import permutations, product

import numpy as np

# The arrays, metres east and north. All face north.
STATIONS = np.array([[-150.0, 0.0], [0.0, 0.0], [150.0, 0.0]])


def bearing(station, place) -> float:
    east, north = np.subtract(place, station)
    return float(np.degrees(np.arctan2(east, north)))


# ANCHOR: cross
def cross(stations, bearings):
    """The point nearest to all the lines of bearing, and its RMS distance from them."""
    angles = np.radians(bearings)
    across = np.column_stack([np.cos(angles), -np.sin(angles)])  # at right angles to each line
    offsets = np.sum(across * stations, axis=1)
    point = np.linalg.lstsq(across, offsets, rcond=None)[0]
    return point, float(np.sqrt(np.mean((across @ point - offsets) ** 2)))


def locate(per_station, stations=STATIONS):
    """One position per transmitter, from each station's unlabelled bearings.

    A station does not know which of its bearings belongs to whom, and lines from different
    transmitters also cross, at places where there is nothing. Of all the ways of matching
    them, take the one whose lines meet best.
    """
    count = min(len(found) for found in per_station)
    if not count:
        return []
    first, *others = per_station
    best = None
    for choice in product(*(permutations(found, count) for found in others)):
        fixes = [cross(stations, lines) for lines in zip(first[:count], *choice, strict=True)]
        cost = sum(miss**2 for _, miss in fixes)
        if best is None or cost < best[0]:
            best = cost, [point for point, _ in fixes]
    return best[1]


# ANCHOR_END: cross
