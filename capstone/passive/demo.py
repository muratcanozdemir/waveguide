"""What the passive radar page's Run button does: two ships sought among the echoes.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from passive import radar, sim

LAGS = 40
MOST = 30.0  # Hz of Doppler shown


def chart(doppler, power, title: str):
    """Doppler up the side, delay along the bottom; darker is stronger."""
    level = 10 * np.log10(radar.relative(power) + 1e-9)
    shade = 255 - np.clip((level - 6) / 25 * 255, 0, 255).astype(np.uint8)
    rows = np.linspace(len(doppler) - 1, 0, 240).round().astype(int)  # the highest Doppler on top
    picture = shade[rows]
    # A shrunk map must not lose a narrow peak: take the darkest of the rows each stands for.
    step = max(len(doppler) // 240, 1)
    for k in range(1, step):
        picture = np.minimum(picture, shade[np.maximum(rows - k, 0)])
    picture = np.repeat(picture, 8, axis=1)
    return {
        "title": title,
        "width": picture.shape[1],
        "height": picture.shape[0],
        "pixels": base64.b64encode(picture.tobytes()).decode(),
        "wide": True,
    }


def run(
    speed: float = 8.0,
    echo_db: float = -35.0,
    seconds: float = 4.0,
    cancel: bool = True,
    seed: int = 1,
):
    rng = np.random.default_rng(int(seed))
    carrier = 509e6
    first = speed * carrier / radar.LIGHT
    ships = [(14.0, first, echo_db), (27.0, -0.6 * first, echo_db - 6)]
    reference, surveillance = sim.scene(seconds, ships, rng)
    left = radar.cancel(surveillance, reference) if cancel else surveillance
    doppler, power = radar.delay_doppler(left, reference, sim.RATE, LAGS, MOST, segment=512)
    found = radar.detect(doppler, power, still=1.0, most=2)

    facts = [["Direct signal and hills removed", "yes" if cancel else "no"]]
    removed = 10 * np.log10(np.mean(np.abs(surveillance) ** 2) / np.mean(np.abs(left) ** 2))
    facts.append(["The surveillance channel got weaker by", f"{removed:.0f} dB"])
    for i, (delay, shift, _) in enumerate(ships, 1):
        match = [d for d in found if abs(d.delay - delay) < 1.5 and abs(d.doppler - shift) < 1]
        said = "not found"
        if match:
            path = match[0].delay * radar.LIGHT / sim.RATE / 1000
            said = f"{match[0].doppler:.1f} Hz, {path:.1f} km of extra path, {match[0].strength:.0f} dB up"
        facts.append([f"Ship {i} ({shift:.1f} Hz)", said])
    title = f"Doppler from -{MOST:.0f} Hz (bottom) to {MOST:.0f} Hz, delay from none to {LAGS} samples"
    return {"images": [chart(doppler, power, title)], "lines": [], "facts": facts}
