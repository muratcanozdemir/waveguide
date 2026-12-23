"""What the direction finding page's Run button does: transmitters, three arrays, a map.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from doa.array import receive
from doa.locate import STATIONS, bearing, locate
from doa.methods import GRID, beamformer, capon, covariance, estimate, music, smooth

DISTANCE = 200.0  # metres from the middle array to each transmitter
WIDTH, HEIGHT, SCALE = 440, 300, 1.0  # the map, pixels and pixels per metre
ORANGE = (217, 72, 15)
BLUE = (59, 130, 196)
NAMES = {"beamformer": "beamformer", "capon": "Capon", "music": "MUSIC"}


def chart(truth, lines, fixes):
    pixels = np.full((HEIGHT, WIDTH, 3), 255, np.uint8)
    y, x = np.mgrid[:HEIGHT, :WIDTH]
    east = (x - WIDTH / 2) / SCALE
    north = (HEIGHT - 12 - y) / SCALE

    def away(place):
        return np.hypot(east - place[0], north - place[1]) * SCALE

    for station, bearings in zip(STATIONS, lines, strict=True):
        for angle in np.radians(bearings):
            along = (east - station[0]) * np.sin(angle) + (north - station[1]) * np.cos(angle)
            off = (east - station[0]) * np.cos(angle) - (north - station[1]) * np.sin(angle)
            pixels[(along > 0) & (np.abs(off) * SCALE < 0.6)] = 190
    for station in STATIONS:
        pixels[away(station) < 6] = 0
    for place in truth:
        pixels[np.abs(away(place) - 8) < 1.2] = ORANGE
    for place in fixes:
        pixels[away(place) < 4] = BLUE
    return {
        "title": "Black: arrays. Grey: bearings. Orange: transmitters. Blue: where the bearings meet.",
        "width": WIDTH,
        "height": HEIGHT,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def decibels(spectrum):
    return [round(float(v), 1) for v in np.maximum(10 * np.log10(spectrum / spectrum.max()), -40)]


def listed(angles) -> str:
    return ", ".join(f"{a:+.1f}°" for a in angles) or "none"


def run(
    angle: float = -10.0,
    apart: float = 12.0,
    snr_db: float = 10.0,
    antennas: int = 8,
    snapshots: int = 200,
    method: str = "music",
    coherent: bool = False,
    smoothing: bool = False,
    phase_error: float = 0.0,
    seed: int = 1,
):
    antennas, snapshots = int(antennas), int(snapshots)
    rng = np.random.default_rng(int(seed))
    angles = [angle, angle + apart] if apart else [angle]
    truth = [
        DISTANCE * np.array([np.sin(np.radians(a)), np.cos(np.radians(a))]) + STATIONS[1] for a in angles
    ]
    subarray = antennas * 3 // 4 if smoothing else None

    lines, middle = [], None
    for i, station in enumerate(STATIONS):
        heard = receive(
            [bearing(station, place) for place in truth],
            snr_db,
            antennas,
            snapshots,
            rng,
            bool(coherent),
            phase_error,
        )
        found, _ = estimate(heard, method, subarray=subarray)
        lines.append(found)
        if i == 1:
            middle = heard
    fixes = locate(lines)

    r = covariance(middle)
    if subarray:
        r = smooth(r, subarray)
    count = len(lines[1])
    spectra = {
        "beamformer": beamformer(r),
        "capon": capon(r),
        "music": music(r, min(max(count, 1), len(r) - 1)),
    }
    errors = [min(np.hypot(*(f - t)) for f in fixes) for t in truth] if fixes else []
    facts = [
        ["Transmitters", f"at {listed(angles)} from the middle array"],
        ["Middle array finds", f"{len(lines[1])}: {listed(lines[1])}"],
        ["Position errors", ", ".join(f"{e:.1f} m" for e in errors) or "no position"],
    ]
    return {
        "images": [chart(truth, lines, fixes)],
        "lines": [
            {
                "title": f"Seen from the middle array, {GRID[0]:.0f}° to {GRID[-1]:.0f}°, dB below the peak",
                "series": [{"name": NAMES[name], "data": decibels(s)} for name, s in spectra.items()],
            }
        ],
        "facts": facts,
    }
