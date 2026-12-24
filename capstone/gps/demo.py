"""What the GPS page's Run button does: a made-up sky, and the search for its satellites.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from gps.acquisition import BLOCK, PER_CHIP, SPREAD, Satellite, acquire, acquire_in_turn, antenna, sky

POOL = 6  # samples of delay shown in one pixel


def heatmap(search):
    """Grey pixels: code delay across, Doppler down, the strongest cell white."""
    rows, _ = search.grid.shape
    pooled = search.grid.reshape(rows, BLOCK // POOL, POOL).max(axis=2)
    pixels = np.sqrt(pooled / pooled.max()) * 255
    pixels = np.repeat(pixels.astype(np.uint8), max(1, 105 // rows), axis=0)
    return {
        "title": f"Satellite {search.prn}: code delay across, Doppler {-SPREAD} to {SPREAD} Hz down",
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def chips(delay: int) -> str:
    return f"{delay / PER_CHIP:.1f}"


def run(
    count: int = 5,
    cn0: float = 42.0,
    coherent: int = 1,
    looks: int = 10,
    show: int = 0,
    seed: int = 1,
    louder: float = 0.0,
    cancel: bool = True,
):
    """louder makes the first satellite that many decibels stronger than it would be."""
    coherent, looks = int(coherent), int(looks)
    rng = np.random.default_rng(int(seed))
    above = sky(int(count), cn0, rng)
    if above and louder:
        first = above[0]
        above[0] = Satellite(first.prn, first.cn0 + louder, first.doppler, first.delay)
    truth = {s.prn: s for s in above}
    search = acquire_in_turn if cancel else acquire
    searches = search(antenna(truth.values(), coherent * looks, rng), coherent, looks)
    found = [s for s in searches if s.found]
    shown = searches[int(show) - 1] if show else max(searches, key=lambda s: s.score)

    def place(s):
        return f"{s.prn}: {s.doppler:.0f} Hz, chip {chips(s.delay)}"

    cut = shown.grid[np.argmax(shown.grid.max(axis=1))]
    cut = [round(float(v), 3) for v in cut / cut.max()]
    listed = [f"{p}: {s.doppler:.0f} Hz, chip {chips(s.delay)}, {s.cn0:.0f} dB-Hz" for p, s in truth.items()]
    return {
        "lines": [
            {
                "title": "Best peak of each satellite, 1 to 32, over the threshold",
                "series": [
                    {"name": "peak over threshold", "data": [round(s.score, 3) for s in searches]},
                    {"name": "threshold", "data": [1] * len(searches)},
                ],
            },
            {
                "title": f"Satellite {shown.prn}: all code delays at its best Doppler",
                "series": [{"name": "correlation power", "data": cut}],
            },
        ],
        "images": [heatmap(shown)],
        "facts": [
            ["In the sky", "\n".join(listed) or "none"],
            ["Found", "\n".join(place(s) for s in found) or "none"],
            ["Missed", ", ".join(str(p) for p in truth if not searches[p - 1].found) or "none"],
            ["False alarms", ", ".join(str(s.prn) for s in found if s.prn not in truth) or "none"],
        ],
    }
