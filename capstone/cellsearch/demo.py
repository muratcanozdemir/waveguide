"""What the cell search page's Run button does: find cells in noise, then ask one to be let in.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import base64

import numpy as np

from cellsearch import access
from cellsearch.block import PERIOD, RATE, SYMBOL, Cell, samples_to_grid
from cellsearch.message import Mib
from cellsearch.search import THRESHOLD, air, search

ECHOES = (1.0, 0.0, 0.5j, 0.0, -0.25)


def picture(values):
    """Loudness of each subcarrier of the four symbols, a symbol to a band of rows."""
    level = np.abs(values)
    pixels = (255 * np.minimum(level / np.percentile(level, 99), 1)).astype(np.uint8)
    pixels = np.repeat(pixels, 16, axis=0)
    return {
        "title": "The block as received: subcarriers across, the four symbols down",
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "pixels": base64.b64encode(pixels.tobytes()).decode(),
        "wide": True,
    }


def run(
    identity: int = 17,
    snr_db: float = 3.0,
    offset_khz: float = 7.0,
    neighbour: bool = True,
    echoes: bool = False,
    distance_km: float = 5.0,
    seed: int = 1,
    later: float = 12.0,
    weaker_db: float = 4.0,
    cancel: bool = True,
):
    """snr_db is the cell's, per subcarrier; offset_khz is the error of the phone's clock.
    The neighbour's block starts later symbols after the cell's: under 4, the two overlap.
    """
    rng = np.random.default_rng(int(seed))
    cell = Cell(int(identity), int(rng.integers(8)), Mib(frame=int(rng.integers(1024)), sib1=164))
    start = int(rng.integers(100, PERIOD // 8 - 6000))
    cells = [(cell, start, 0.0)]
    if neighbour:
        other = Cell((int(identity) + 301) % 1008, int(rng.integers(8)), cell.mib)
        cells.append((other, start + round(float(later) * SYMBOL), -float(weaker_db)))
    samples = air(cells, snr_db, rng, 1e3 * offset_khz, ECHOES if echoes else (1.0,))
    found, heights = search(samples, cancelling=bool(cancel))

    step = len(heights) // 480 + 1
    shown = [round(float(heights[i : i + step].max()), 1) for i in range(0, len(heights), step)]
    result = {
        "lines": [
            {
                "title": f"Primary signal: correlation over the noise, {1000 * len(heights) / RATE:.1f} ms",
                "series": [
                    {"name": "best of three", "data": shown},
                    {"name": "threshold", "data": [THRESHOLD] * len(shown)},
                ],
            }
        ]
    }
    facts = [["Cells found", str(len(found))]]
    for f in found:
        facts.append(
            [
                f"Cell {f.cell.identity}",
                f"frame {f.cell.mib.frame}, block {f.cell.index}, carrier off by {f.offset / 1e3:.2f} kHz",
            ]
        )
    if found:
        best = found[0]
        turned = samples * np.exp(-2j * np.pi * best.offset / RATE * np.arange(len(samples)))
        result["images"] = [picture(samples_to_grid(turned, best.start))]
        result["points"] = {
            "title": "Broadcast channel of the strongest cell, equalised",
            "data": [[round(float(v.real), 3), round(float(v.imag), 3)] for v in best.symbols],
            "ideal": [[a, b] for a in (-0.707, 0.707) for b in (-0.707, 0.707)],
        }
        preamble = int(rng.integers(access.PREAMBLES))
        # The phone sends weakly from far off: the cell hears it 12 dB under the noise.
        heard = access.detect(access.receive([(preamble, 1000 * distance_km, 1.0)], -12.0, rng))
        mine = [h for h in heard if h.preamble == preamble]
        facts.append(["Phone asks to be let in with preamble", str(preamble)])
        if mine:
            facts += [
                ["Cell hears it", f"{mine[0].delay * 1e6:.1f} µs late: {mine[0].distance_m / 1000:.2f} km"],
                ["Timing advance it sends back", f"{mine[0].advance} steps"],
            ]
        else:
            facts.append(["Cell hears it", "no: the phone would try again, louder"])
    result["facts"] = facts
    return result
