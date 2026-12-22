"""What the cellular page's map does: who serves each spot, and how well a user there hears it.

run() takes the page's controls and returns plain lists and strings for it to draw. Shadowing
is left out, so that the map shows the geometry.
"""

from __future__ import annotations

import base64

import numpy as np

from cellular.geometry import Layout
from cellular.radio import received_db, sinr_db

WIDE, HIGH = 12.0, 9.0  # of the map, in cell radii
COLUMNS, ROWS = 200, 150
# One colour for each share of the spectrum.
COLOURS = np.array(
    [
        (78, 137, 200),
        (232, 146, 60),
        (90, 170, 100),
        (200, 90, 130),
        (150, 120, 200),
        (180, 160, 60),
        (80, 170, 180),
    ]
)


def _to_point(x, y):
    """A place on the map, given from its top left corner as fractions of its size."""
    return x * WIDE + 1j * (1 - y) * HIGH


def _at(layout: Layout, points, exponent: float):
    """(server, SINR in dB) at each point, a few at a time to spare the browser's memory."""
    parts = [
        sinr_db(layout, received_db(layout, chunk, exponent))
        for chunk in np.array_split(points, len(points) // 2000 + 1)
    ]
    return tuple(np.concatenate(values) for values in zip(*parts, strict=True))


def run(reuse: int = 3, exponent: float = 4.0, x: float = 0.55, y: float = 0.45):
    layout = Layout(int(reuse))
    column, row = np.meshgrid((np.arange(COLUMNS) + 0.5) / COLUMNS, (np.arange(ROWS) + 0.5) / ROWS)
    spots = _to_point(column, row).ravel()
    server, sinr = _at(layout, spots, exponent)

    # Colour says which share of the spectrum serves a spot, and brightness how good it is.
    bright = 0.25 + 0.75 * np.clip((sinr + 5) / 30, 0, 1)
    pixels = (COLOURS[layout.group[server]] * bright[:, None]).astype(np.uint8)

    user = _to_point(float(x), float(y))
    mine, here = (values[0] for values in _at(layout, np.array([user]), exponent))
    interferes = (layout.group == layout.group[mine]) & (np.arange(layout.cells) != mine)

    def disc(centre_distance, radius, colour):
        pixels[centre_distance < radius] = colour

    # Every station in view, its copies round the wrapped surface included.
    nearest = layout.distance(spots)
    cell = nearest.argmin(axis=1)
    closest = nearest[np.arange(len(spots)), cell]
    disc(closest, 0.12, (0, 0, 0))
    disc(np.where(interferes[cell], closest, np.inf), 0.2, (220, 0, 0))
    disc(np.where(cell == mine, closest, np.inf), 0.2, (255, 255, 255))
    disc(np.abs(spots - user), 0.22, (0, 0, 0))
    disc(np.abs(spots - user), 0.13, (255, 230, 0))

    return {
        "images": [
            {
                "title": "Click to move the user (yellow). Its station is white; red ones are noise to it.",
                "width": COLUMNS,
                "height": ROWS,
                "pixels": base64.b64encode(pixels.tobytes()).decode("ascii"),
                "click": ["x", "y"],
            }
        ],
        "facts": [
            ["Signal to interference and noise here", f"{here:.1f} dB"],
            ["Bound for this user", f"{np.log2(1 + 10 ** (here / 10)) / layout.reuse:.2f} bit/s per Hz"],
            ["Median over the map", f"{np.median(sinr):.1f} dB"],
            ["Worst 5% of the map", f"below {np.percentile(sinr, 5):.1f} dB"],
        ],
    }
