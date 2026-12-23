"""What the radar page's Run button does: a road ahead, its echoes and what is made of them.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from radar.processing import detect, range_doppler, threshold
from radar.scene import ANTENNAS, CHIRPS, PERIOD, RANGE_CELL, REACH, TOP_SPEED, WAVELENGTH, Target, echoes

# The rest of the road: an oncoming car, a parked one and someone walking.
TRAFFIC = (Target(70, -15, -8), Target(25, 0, 25), Target(12, 1.5, -30, 1))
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


def heatmap(power, found):
    """Range across, speed down, grey in decibels, a box around each detection."""
    decibels = 10 * np.log10(power + 1e-12)
    floor = np.median(decibels)
    grey = np.clip((decibels - floor) / max(decibels.max() - floor, 1) * 255, 0, 255)
    tall = CHIRPS * 2 // power.shape[0]  # fewer chirps make coarser rows, not a shorter picture
    pixels = np.repeat(np.repeat(grey.astype(np.uint8)[:, :, None], 3, axis=2), tall, axis=0)
    y, x = np.mgrid[: pixels.shape[0], : pixels.shape[1]]
    for d in found:
        box = np.maximum(np.abs(y - (d.row + 0.5) * tall), np.abs(x - d.column))
        pixels[(box >= 5) & (box < 7)] = ORANGE
    return picture("Range across (0 to 128 m), speed down (approaching at the top)", pixels)


def road(targets, found):
    """Seen from above, the radar at the bottom: circles where things are, dots where it says."""
    width, height, scale = 360, 270, 2.0
    pixels = np.full((height, width, 3), 255, np.uint8)
    y, x = np.mgrid[:height, :width]

    def away(distance, angle):
        column = width / 2 + scale * distance * np.sin(np.radians(angle))
        row = height - 1 - scale * distance * np.cos(np.radians(angle))
        return np.hypot(x - column, y - row)

    for ring in (25, 50, 75, 100, 125):
        pixels[np.abs(away(0, 0) - scale * ring) < 0.6] = 215
    pixels[away(0, 0) < 6] = 0
    for t in targets:
        pixels[np.abs(away(t.distance, t.angle) - 7) < 1.2] = ORANGE
    for d in found:
        pixels[away(d.distance, d.angle) < 3.5] = BLUE
    return picture("From above, rings every 25 m. Orange: what is there. Blue: what the radar says.", pixels)


def describe(d) -> str:
    moving = (
        "standing" if abs(d.speed) < 0.2 else f"{abs(d.speed):.1f} m/s {'away' if d.speed > 0 else 'closer'}"
    )
    return f"{d.distance:.1f} m, {moving}, {d.angle:+.0f}°, {d.snr_db:.0f} dB"


def run(
    distance: float = 40.0,
    speed: float = 8.0,
    angle: float = -10.0,
    apart: float = 0.0,
    strength: float = 10.0,
    chirps: int = CHIRPS,
    traffic: bool = True,
    seed: int = 1,
):
    chirps = int(chirps)
    rng = np.random.default_rng(int(seed))
    targets = [Target(distance, speed, angle)]
    if apart:
        targets.append(Target(distance, speed, angle + apart))
    if traffic:
        targets += TRAFFIC
    frame = echoes(targets, strength, rng, chirps)
    found = detect(frame)

    power = np.sum(np.abs(range_doppler(frame)) ** 2, axis=0)
    row = int(round(2 * speed / WAVELENGTH * chirps * PERIOD + chirps // 2)) % chirps
    level = threshold(power, ANTENNAS)

    def decibels(values):
        return [round(float(v), 1) for v in 10 * np.log10(values + 1e-12)]

    listed = "\n".join(describe(d) for d in found)
    return {
        "images": [road(targets, found), heatmap(power, found)],
        "lines": [
            {
                "title": "All ranges at your car's speed, dB: an echo counts where it crosses the threshold",
                "series": [
                    {"name": "power", "data": decibels(power[row])},
                    {"name": "threshold", "data": decibels(level[row])},
                ],
            }
        ],
        "facts": [
            ["Detected", listed or "nothing"],
            ["Cells", f"{RANGE_CELL:.2f} m by {WAVELENGTH / (2 * chirps * PERIOD):.2f} m/s"],
            ["Unambiguous", f"up to {REACH:.0f} m and {TOP_SPEED:.1f} m/s either way"],
        ],
    }
