"""What the AIS page's Run button does: ships off a harbour, heard and mapped.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from ais import air, message
from ais.radio import receive

SIZE = 320  # pixels of the map
SPAN = 0.13  # degrees of latitude from the middle to the edge


def chart(ships, heard):
    """North up: a circle where each ship is, a dot where the receiver put it."""
    pixels = np.full((SIZE, SIZE, 3), 255, np.uint8)
    y, x = np.mgrid[:SIZE, :SIZE]
    half_width = SPAN / np.cos(np.radians(air.HERE[0]))

    def away(latitude, longitude):
        column = (longitude - air.HERE[1]) / half_width * SIZE / 2 + SIZE / 2
        row = SIZE / 2 - (latitude - air.HERE[0]) / SPAN * SIZE / 2
        return np.hypot(x - column, y - row)

    pixels[np.abs(away(*air.HERE) - 0.45 * SIZE) < 0.7] = 210  # a range ring
    pixels[away(*air.HERE) < 4] = 0
    for ship in ships:
        pixels[np.abs(away(ship.latitude, ship.longitude) - 8) < 1.2] = (217, 72, 15)
    for said in heard.values():
        if "latitude" in said:
            pixels[away(said["latitude"], said["longitude"]) < 4] = (59, 130, 196)
    return {
        "title": "North up. Orange circles: where the ships are. Blue dots: where they are heard to be.",
        "width": SIZE,
        "height": SIZE,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def describe(said) -> str:
    parts = [said.get("name", "no name heard")]
    if "latitude" in said:
        parts.append(f"{said['speed']:.1f} kt towards {said['course']:.0f}°")
        parts.append(f"at {said['latitude']:.3f}, {said['longitude']:.3f}")
    else:
        parts.append("no position")
    return ", ".join(parts)


def run(count: int = 5, snr_db: float = 14.0, seed: int = 1):
    rng = np.random.default_rng(int(seed))
    ships = air.fleet(int(count), rng)
    sent = []
    for ship in ships:
        place = (ship.latitude, ship.longitude, ship.speed, ship.course)
        sent += [message.position_report(ship.mmsi, *place), message.static_report(ship.mmsi, ship.name)]
    sent = [sent[i] for i in rng.permutation(len(sent))]
    samples = air.listen(sent, snr_db, rng)

    found = [payload for _, payload in receive(samples)]
    heard: dict[int, dict] = {}
    for payload in found:
        said = message.parse(payload)
        heard.setdefault(said["mmsi"], {}).update(said)

    good = sum(payload in sent for payload in found)
    facts = [["Messages read", f"{good} of {len(sent)}"], ["Wrong messages accepted", str(len(found) - good)]]
    facts += [[str(mmsi), describe(said)] for mmsi, said in sorted(heard.items())]
    slot = air.SLOT * 5
    return {
        "images": [chart(ships, heard)],
        "lines": [
            {
                "title": "The first message: strength, with the quiet around it",
                "series": [
                    {"name": "magnitude", "data": [round(float(v), 3) for v in np.abs(samples[:slot:2])]}
                ],
            }
        ],
        "facts": facts,
    }
