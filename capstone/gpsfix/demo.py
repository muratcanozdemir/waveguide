"""What the position page's Run button does: record a made-up sky, and find where you are.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from gpsfix.orbits import geodetic, local
from gpsfix.radio import IONOSPHERE, record, visible
from gpsfix.receiver import receive

SIZE = 300
ORANGE = (217, 72, 15)
BLUE = (59, 130, 196)


def picture(title, pixels):
    return {
        "title": title,
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def canvas():
    pixels = np.full((SIZE, SIZE, 3), 255, np.uint8)
    y, x = np.mgrid[:SIZE, :SIZE]

    def away(east, north):
        """Pixels from a point given as fractions of the half width, north up."""
        return np.hypot(x - SIZE / 2 * (1 + east), y - SIZE / 2 * (1 - north))

    return pixels, away


def scatter(errors):
    """Where the fixes fell about the true place."""
    furthest = np.max(np.hypot(errors[:, 0], errors[:, 1])) if len(errors) else 0
    ring = next(r for r in (2, 5, 10, 20, 50, 100, 1000, 1e6) if furthest <= 2 * r)
    pixels, away = canvas()
    for k in (1, 2):
        pixels[np.abs(away(0, 0) - k * SIZE / 2 / 2.2) < 0.7] = 210
    pixels[away(0, 0) < 6] = ORANGE
    for east, north, _ in errors:
        pixels[away(east / (2.2 * ring), north / (2.2 * ring)) < 2.5] = BLUE
    return picture(f"The fixes (blue) about the true place (orange), rings every {ring:g} m", pixels)


def heavens(sky, used):
    """The sky seen from the ground: overhead in the middle, the horizon at the rim."""
    pixels, away = canvas()
    for elevation in (0, 30, 60):
        pixels[np.abs(away(0, 0) - (90 - elevation) / 90 * 0.95 * SIZE / 2) < 0.7] = 210
    for s in sky:
        r = 0.95 * (90 - s.elevation) / 90
        at = away(r * np.sin(np.radians(s.azimuth)), r * np.cos(np.radians(s.azimuth)))
        if s.prn in used:
            pixels[at < 7] = BLUE
        else:
            pixels[np.abs(at - 6) < 1.2] = ORANGE
    return picture("The sky, north up. Filled: used in the fix. Rings: in view but not used.", pixels)


def run(
    latitude: float = 41.0,
    longitude: float = 29.0,
    hour: float = 12.0,
    cn0: float = 45.0,
    count: int = 12,
    ionosphere: bool = False,
    seed: int = 1,
):
    rng = np.random.default_rng(int(seed))
    sky = visible(latitude, longitude, int(hour) * 3600, cn0)
    delay = IONOSPHERE if ionosphere else 0.0
    samples, truth = record(latitude, longitude, int(hour) * 3600, sky, rng, delay)
    # The receiver is given the orbits of the highest satellites, as many as asked for.
    result = receive(samples, [s.prn for s in sky[: int(count)]])

    facts = [
        ["In view", f"{len(sky)} satellites"],
        ["Time read from", f"{len(result.used)} of {min(int(count), len(sky))} asked for"],
    ]
    frame = local(latitude, longitude)
    errors = np.array([frame @ (f.position - truth) for f in result.fixes]).reshape(-1, 3)
    lines = []
    if result.fixes:
        mean = np.mean([f.position for f in result.fixes], axis=0)
        lat, lon, height = geodetic(mean)
        east, north, up = frame @ (mean - truth)
        facts += [
            ["Position", f"{lat:.5f}, {lon:.5f}, {height:.0f} m up"],
            ["Error of the average", f"{np.hypot(east, north):.1f} m across, {abs(up):.1f} m in height"],
            ["Dilution of precision", f"{result.fixes[-1].dilution:.1f}"],
        ]
        lines = [
            {
                "title": "Error of each fix, m, one every 50 ms once the loops have settled",
                "series": [
                    {"name": "across", "data": [round(float(v), 2) for v in np.hypot(*errors[:, :2].T)]},
                    {"name": "height", "data": [round(float(abs(v)), 2) for v in errors[:, 2]]},
                ],
            }
        ]
    else:
        facts.append(["Position", "no fix: four satellites are needed"])
    return {"images": [scatter(errors), heavens(sky, result.used)], "lines": lines, "facts": facts}
