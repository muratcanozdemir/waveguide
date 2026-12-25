"""What the Wi-Fi page's Run button does: beacons sent, spoilt, and read.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from wifi import mac, phy
from wifi.air import through
from wifi.receiver import receive

SIZE = 240  # pixels of the constellation
REACH = 1.6
NETWORKS = ("Kahve", "waveguide", "lighthouse", "attic", "library", "ferry", "bakery", "platform 2")


def chart(symbols):
    """Every data subcarrier of every frame, after the channel has been divided out."""
    pixels = np.full((SIZE, SIZE, 3), 255, np.uint8)
    pixels[SIZE // 2] = pixels[:, SIZE // 2] = 210
    if len(symbols):
        x = ((symbols.real / REACH + 1) * SIZE / 2).astype(int)
        y = ((1 - symbols.imag / REACH) * SIZE / 2).astype(int)
        inside = (x >= 0) & (x < SIZE - 1) & (y >= 0) & (y < SIZE - 1)
        for dx in (0, 1):
            for dy in (0, 1):
                pixels[y[inside] + dy, x[inside] + dx] = (59, 130, 196)
    return {
        "title": "The data subcarriers as the receiver sees them",
        "width": SIZE,
        "height": SIZE,
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
    }


def run(
    count: int = 4,
    mbps: int = 24,
    snr_db: float = 22.0,
    echo: float = 0.4,
    offset_khz: float = 60.0,
    seed: int = 1,
):
    rng = np.random.default_rng(int(seed))
    names = [NETWORKS[i] for i in rng.permutation(len(NETWORKS))[: int(count)]]
    sent = []
    for i, name in enumerate(names):
        address = "02:" + ":".join(f"{v:02x}" for v in rng.integers(0, 256, 5))
        sent.append(mac.beacon(name, address, i))
    frames = [phy.transmit(psdu, int(mbps), seed=int(rng.integers(1, 128))) for psdu in sent]
    samples = through(frames, snr_db, rng, echo, 1000 * offset_khz)
    found = receive(samples)
    good = [f for f in found if f.ok and f.psdu in sent]

    facts = [["Frames read", f"{len(good)} of {len(sent)}"]]
    if good:
        facts.append(["Frequency offset measured", f"{np.median([f.offset for f in good]) / 1000:.1f} kHz"])
        facts.append(["Signal to noise measured", f"{np.median([f.snr_db for f in good]):.0f} dB"])
    facts += [[f.frame.network, f.frame.addresses[1]] for f in good]
    symbols = np.concatenate([f.constellation.ravel() for f in found]) if found else np.empty(0, complex)
    shown = np.abs(samples[: 200 + 480])
    return {
        "images": [chart(symbols)],
        "lines": [
            {
                "title": "The start of the first frame: ten short symbols, two long ones, then data",
                "series": [{"name": "magnitude", "data": [round(float(v), 3) for v in shown]}],
            }
        ],
        "facts": facts,
    }
