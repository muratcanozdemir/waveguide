"""Four unknowns from four or more distances: where the antenna is, and what its clock says."""

from __future__ import annotations

import numpy as np

from gpsfix.orbits import LIGHT, satellite, seen_from


# ANCHOR: solve
def solve(prns, sent, ranges):
    """Least squares by Gauss-Newton, from the centre of the Earth.

    sent holds when each satellite sent what is being received, and ranges the pseudoranges:
    the speed of light times the difference between that and the receiver's clock. Returns
    the position, the clock's error in seconds and the dilution of precision, which is how
    many times a range error grows in the position.
    """
    positions = np.array([satellite(p, t) for p, t in zip(prns, sent, strict=True)])
    ranges = np.asarray(ranges, dtype=float)
    estimate = np.zeros(4)  # x, y, z and the clock's error as a distance
    for _ in range(10):
        towards = seen_from(positions, estimate[:3]) - estimate[:3]
        distance = np.linalg.norm(towards, axis=1)
        slope = np.column_stack([-towards / distance[:, None], np.ones(len(ranges))])
        change = np.linalg.lstsq(slope, ranges - distance - estimate[3], rcond=None)[0]
        estimate += change
        if np.linalg.norm(change) < 1e-4:
            break
    dilution = float(np.sqrt(np.trace(np.linalg.inv(slope.T @ slope)[:3, :3])))
    return estimate[:3], estimate[3] / LIGHT, dilution


# ANCHOR_END: solve
