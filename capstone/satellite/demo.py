"""What the satellite page's Run button does: one pass, with its Doppler, its rain and its data.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np

from satellite import budget
from satellite.budget import CARRIER, SYMBOL_RATE, Rain
from satellite.orbit import Pass
from satellite.session import run_pass


def rounded(values, places: int = 1):
    return [round(float(v), places) for v in values]


def run(
    altitude_km: float = 550.0,
    highest_deg: float = 80.0,
    rain_db: float = 0.0,
    mode: str = "adaptive",
    margin_db: float = 1.0,
    delay: float = 1.0,
    tracking: str = "second order",
    seed: int = 1,
):
    """delay is the age of the SNR report that the satellite chooses its coding from."""
    orbit = Pass(1e3 * altitude_km, float(highest_deg))
    result = run_pass(
        orbit, Rain(rain_db), mode, margin_db, delay, tracking=tracking, frames=4, seed=int(seed)
    )
    t = result.times
    chosen = [s.efficiency for s in result.schemes]
    return {
        "lines": [
            {
                "title": "Over the pass: elevation, tens of degrees, and Es/N0, dB",
                "series": [
                    {"name": "Es/N0", "data": rounded(result.snr_db)},
                    {"name": "elevation / 10", "data": rounded(orbit.elevation_deg(t) / 10)},
                ],
            },
            {
                "title": "Doppler shift, hundreds of kHz",
                "series": [{"name": "shift", "data": rounded(orbit.doppler(t, CARRIER) / 1e5, 3)}],
            },
            {
                "title": "Megabits a second: sent for, and got through",
                "series": [
                    {"name": "scheme chosen", "data": rounded(np.array(chosen) * SYMBOL_RATE / 1e6)},
                    {"name": "delivered", "data": rounded(result.efficiency * SYMBOL_RATE / 1e6)},
                ],
            },
        ],
        "facts": [
            ["Time above 10 degrees", f"{2 * orbit.half:.0f} s"],
            ["Es/N0, lowest and highest", f"{result.snr_db.min():.1f} to {result.snr_db.max():.1f} dB"],
            ["Largest Doppler shift", f"{abs(orbit.doppler(orbit.half, CARRIER)) / 1e3:.0f} kHz"],
            ["Data delivered", f"{result.gigabytes:.2f} GB of a limit of {result.shannon_gigabytes:.2f}"],
            ["Frames lost", f"{result.failed} of {result.frames}"],
            [
                "Clear-sky Es/N0 at the highest point",
                f"{float(budget.snr_db(orbit, 0.0)):.1f} dB",
            ],
        ],
    }
