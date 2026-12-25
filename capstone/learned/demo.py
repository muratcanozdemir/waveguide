"""What the learned receiver page's Run button does: three receivers on one link.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from learned.compare import NAMES, compare
from learned.link import ECHOES, Link, send

SIZE = 240  # pixels of the constellation


def cloud(samples):
    pixels = np.full((SIZE, SIZE, 3), 255, np.uint8)
    pixels[SIZE // 2] = pixels[:, SIZE // 2] = 210
    x = ((samples.real / 2 + 1) * SIZE / 2).astype(int)
    y = ((1 - samples.imag / 2) * SIZE / 2).astype(int)
    inside = (x >= 0) & (x < SIZE - 1) & (y >= 0) & (y < SIZE - 1)
    for dx in (0, 1):
        for dy in (0, 1):
            pixels[y[inside] + dy, x[inside] + dx] = (59, 130, 196)
    return {
        "title": "What arrives: 16-QAM after everything the link does to it",
        "width": SIZE,
        "height": SIZE,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
    }


def run(
    snr_db: float = 19.0,
    drive: float = 1.0,
    echoes: bool = True,
    wander: float = 0.0,
    training: int = 4000,
    seed: int = 1,
):
    link = Link(snr_db, ECHOES if echoes else (1,), drive, wander)
    wrong = compare(link, int(training), testing=20_000, seed=int(seed), steps=2000)
    facts = [
        [name.capitalize(), f"{value:.2%} of bits wrong"] for name, value in zip(NAMES, wrong, strict=True)
    ]
    facts.append(["Fewest errors", NAMES[int(np.argmin(wrong))]])
    _, received = send(1500, link, np.random.default_rng(int(seed)))
    return {"images": [cloud(received)], "lines": [], "facts": facts}
