"""What the CDMA page's Run button does: a rake receiver, and an uplink with power control.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np

from cdma.downlink import downlink, qpsk
from cdma.uplink import uplink

SHOWN = 400  # symbols in the constellation


def run(
    paths: str = "four",
    fingers: int = 4,
    users: int = 8,
    ebn0_db: float = 10.0,
    others: int = 4,
    far_db: float = 20.0,
    control: bool = True,
    seed: int = 1,
):
    """users share the downlink; others is the number of phones on the uplink, whose path
    losses are spread from 0 to far_db.
    """
    down = downlink(int(users), int(fingers), paths, ebn0_db, symbols=600, seed=int(seed))
    one = downlink(int(users), 1, paths, ebn0_db, symbols=600, seed=int(seed))
    distances = np.linspace(0, far_db, int(others))
    up = uplink(list(distances), control, slots=300, seed=int(seed))

    ideal = qpsk([0, 0, 0, 1, 1, 0, 1, 1])
    near, far = 0, len(distances) - 1
    return {
        "points": {
            "title": "What the rake puts out for your user, and where it should be",
            "data": [[round(float(s.real), 3), round(float(s.imag), 3)] for s in down.symbols[:SHOWN]],
            "ideal": [[float(s.real), float(s.imag)] for s in ideal],
        },
        "lines": [
            {
                "title": "The searcher: pilot power against delay, chips",
                "series": [{"name": "power", "data": [round(float(v), 3) for v in down.profile]}],
            },
            {
                "title": "Uplink: power arriving at the base station, dB, over 0.2 s",
                "series": [
                    {"name": "nearest phone", "data": [round(float(v), 1) for v in up.received_db[near]]},
                    {"name": "farthest phone", "data": [round(float(v), 1) for v in up.received_db[far]]},
                ],
            },
        ],
        "facts": [
            ["Fingers placed at delays", ", ".join(map(str, sorted(down.delays)))],
            ["Downlink bits wrong, with these fingers", f"{down.errors:.2%}"],
            ["Downlink bits wrong, with one finger", f"{one.errors:.2%}"],
            ["Uplink bits wrong, nearest phone", f"{up.errors[near]:.2%}"],
            ["Uplink bits wrong, farthest phone", f"{up.errors[far]:.2%}"],
        ],
    }
