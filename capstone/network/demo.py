"""What the packet network page's Run button does: two users, twenty seconds.

run() takes the page's controls and returns plain lists and strings for it to draw.
"""

from __future__ import annotations

import numpy as np
from stage20_congestion.signals import jain_index

from network.scenario import BOTTLENECK
from network.scenario import run as simulate

KILOBITS = 12  # in a packet of 1500 bytes


def series(name, values):
    return {"name": name, "data": [round(float(v), 2) for v in values]}


def run(
    control: str = "reno",
    other: str = "reno",
    loss: float = 0.0,
    retries: int = 3,
    places: int = 30,
    cut_at: float = 0.0,
    seed: int = 1,
    discipline: str = "tail",
):
    """loss is in percent of the packets on A's radio link; cut_at 0 leaves every link whole."""
    got = simulate(
        control=control,
        other=other,
        loss=loss / 100,
        retries=int(retries),
        places=int(places),
        cut_at=cut_at or None,
        seed=int(seed),
        discipline=discipline,
    )
    names = (f"A to B ({control})", f"C to D ({other})")
    # The second half, when the start is long past.
    half = len(got.times) // 2
    rates = [float(rate[half:].mean()) * KILOBITS / 1000 for rate in got.rates]
    facts = [
        [f"{name}, last 10 s", f"{rate:.2f} Mbit/s, round trip {1000 * trip:.0f} ms"]
        for name, rate, trip in zip(names, rates, got.round_trips, strict=True)
    ]
    facts.append(["Fairness (Jain)", f"{jain_index(rates):.2f}" if sum(rates) else "nothing arrived"])
    facts += [[what.capitalize(), str(number)] for what, number in got.counts.items()]
    return {
        "lines": [
            {
                "title": f"Delivered, Mbit/s, each quarter second. The slowest link carries "
                f"{BOTTLENECK * KILOBITS / 1000:g}.",
                "series": [
                    series(n, np.asarray(r) * KILOBITS / 1000) for n, r in zip(names, got.rates, strict=True)
                ],
            },
            {
                "title": "Window, packets",
                "series": [series(n, w) for n, w in zip(names, got.windows, strict=True)],
            },
            {
                "title": "Packets waiting at R1 to cross the backbone",
                "series": [series("queue", got.queue)],
            },
        ],
        "facts": facts,
    }
