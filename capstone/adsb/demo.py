"""What the ADS-B page's Run button does: a sky of aircraft, heard and mapped.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from adsb.radio import LENGTH, receive
from adsb.sky import HERE, REACH, fleet, listen
from adsb.tracker import track

SIZE = 320  # pixels of the map
EDGE = 1.1  # the map reaches this much further than the aircraft


def chart(aircraft, heard):
    """North up: a circle where each aircraft is, a dot where the receiver put it."""
    pixels = np.full((SIZE, SIZE, 3), 255, np.uint8)
    y, x = np.mgrid[:SIZE, :SIZE]
    half_height = EDGE * REACH
    half_width = half_height / np.cos(np.radians(HERE[0]))

    def away(latitude, longitude):
        column = (longitude - HERE[1]) / half_width * SIZE / 2 + SIZE / 2
        row = SIZE / 2 - (latitude - HERE[0]) / half_height * SIZE / 2
        return np.hypot(x - column, y - row)

    pixels[np.abs(away(*HERE) - 0.45 * SIZE) < 0.7] = 210  # a range ring
    pixels[away(*HERE) < 4] = 0
    for a in aircraft:
        pixels[np.abs(away(a.latitude, a.longitude) - 8) < 1.2] = (217, 72, 15)
    for known in heard.values():
        if "latitude" in known:
            pixels[away(known["latitude"], known["longitude"]) < 4] = (59, 130, 196)
    return {
        "title": "North up. Orange circles: where they are. Blue dots: where the receiver puts them.",
        "width": SIZE,
        "height": SIZE,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def describe(known) -> str:
    parts = [known.get("callsign", "no name")]
    if "altitude" in known:
        parts.append(f"{known['altitude']} ft")
    if "speed" in known:
        parts.append(f"{known['speed']:.0f} kt towards {known['track']:.0f}°")
    if "latitude" in known:
        parts.append(f"at {known['latitude']:.3f}, {known['longitude']:.3f}")
    else:
        parts.append("no position")
    return ", ".join(parts)


def run(
    count: int = 8,
    snr_db: float = 15.0,
    milliseconds: float = 100.0,
    correct: bool = True,
    seed: int = 1,
):
    rng = np.random.default_rng(int(seed))
    aircraft = fleet(int(count), rng)
    samples, sent = listen(aircraft, milliseconds, snr_db, rng)
    found = receive(samples, correct)
    real = {bits.tobytes() for bits, _ in sent}
    good = [bits for _, bits, _ in found if bits.tobytes() in real]
    heard = track([bits for _, bits, _ in found])

    first = int(sent[0][1])
    shown = np.abs(samples[max(first - 40, 0) : first + LENGTH // 3])
    facts = [
        ["Messages decoded", f"{len(good)} of {len(sent)}"],
        ["Repaired by one bit", str(sum(repaired for *_, repaired in found))],
        ["Wrong messages accepted", str(len(found) - len(good))],
    ]
    facts += [[f"{address:06X}", describe(known)] for address, known in sorted(heard.items())]
    return {
        "images": [chart(aircraft, heard)],
        "lines": [
            {
                "title": "The first third of a message: preamble, then bits, magnitude",
                "series": [{"name": "magnitude", "data": [round(float(v), 3) for v in shown]}],
            }
        ],
        "facts": facts,
    }
