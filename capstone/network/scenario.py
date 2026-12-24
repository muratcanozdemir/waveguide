"""Two users share a path across a backbone that has a longer way round.

    A ─┐              ┌─ B
       R1 ════ R2 ════┤
    C ─┘ ╲          ╱ └─ D
          ╲── R3 ──╱

The link from R1 to R2 is the slowest on the way. The access link of A is a radio link, which
loses packets.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from network.links import Network, Spec
from network.transport import Receiver, Sender

FLOWS = (("A", "B"), ("C", "D"))
BOTTLENECK = 400.0  # packets a second
NOTICE = 0.5  # seconds before the routers know a link is cut
STEP = 0.25  # seconds between samples


def links(places: int = 30) -> list[Spec]:
    return [
        Spec("A", "R1", 1000, 0.005, 60, lossy=True),
        Spec("C", "R1", 1000, 0.005, 60),
        Spec("R1", "R2", BOTTLENECK, 0.020, places),
        Spec("R1", "R3", 250, 0.030, places),
        Spec("R3", "R2", 250, 0.030, places),
        Spec("R2", "B", 1000, 0.005, 60),
        Spec("R2", "D", 1000, 0.005, 60),
    ]


@dataclass
class Result:
    times: np.ndarray
    rates: list[np.ndarray]  # packets a second handed to each receiver, sample by sample
    windows: list[np.ndarray]
    queue: np.ndarray  # packets waiting at R1 for the backbone
    delivered: list[int]
    round_trips: list[float]  # mean, seconds
    counts: dict


def run(
    seconds: float = 20.0,
    control: str = "reno",
    other: str = "reno",
    loss: float = 0.0,
    retries: int = 0,
    places: int = 30,
    cut_at: float | None = None,
    flows: int = 2,
    seed: int = 1,
    discipline: str = "tail",
) -> Result:
    """control is what A runs and other what C runs; window-limited "none" holds 20 packets.

    discipline is how every router queues: "tail", "early" or "fair".
    """
    network = Network(links(places), np.random.default_rng(seed), loss, retries, discipline)
    senders, receivers = [], []
    for i, ((a, b), how) in enumerate(zip(FLOWS[:flows], (control, other), strict=False)):
        senders.append(Sender(network, i, a, b, how))
        receivers.append(Receiver(network, i, b, a))
        network.clock.after(0.5 * i, senders[i].start)
    if cut_at is not None:
        network.clock.after(cut_at, network.cut, "R1", "R2", NOTICE)

    times = np.arange(1, int(round(seconds / STEP)) + 1) * STEP
    windows = [[] for _ in senders]
    queue = []
    for t in times:
        network.clock.run(t)
        for history, sender in zip(windows, senders, strict=True):
            history.append(sender.window)
        hop = network.tables["R1"].get("B")
        queue.append(len(network.directions["R1", hop]) if hop else 0)

    edges = np.concatenate([[0.0], times])
    return Result(
        times,
        [np.histogram(r.arrivals, edges)[0] / STEP for r in receivers],
        [np.array(w) for w in windows],
        np.array(queue),
        [r.expected for r in receivers],
        [float(np.mean([trip for _, trip in s.trips])) if s.trips else 0.0 for s in senders],
        network.count,
    )
