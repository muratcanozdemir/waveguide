"""Stage 20 — sharing a path: windows, congestion control and fairness.

A window is the number of packets a sender may have unacknowledged. Time in these models is
counted in round trips.
"""

from __future__ import annotations

import numpy as np


# ANCHOR: window
def window_throughput(window: float, round_trip: float, capacity: float) -> float:
    """Packets a second: a window every round trip, up to what the slowest link carries."""
    return min(window / round_trip, capacity)


def jain_index(shares) -> float:
    """1 when all get the same, 1/n when one of n gets everything."""
    x = np.asarray(shares, dtype=float)
    return float(x.sum() ** 2 / (len(x) * np.sum(x**2)))


# ANCHOR_END: window


# ANCHOR: aimd
def share(start, capacity: float, rounds: int, add=(1.0, 0.0), cut=(0.5, 0.0)):
    """Several senders on one link, all told at once when it is full.

    While the windows fit, each becomes window * (1 + add[1]) + add[0]; when their sum
    exceeds the capacity each becomes window * cut[0] - cut[1]. The defaults are additive
    increase and multiplicative decrease. Returns the windows after every round.
    """
    windows = np.asarray(start, dtype=float)
    history = [windows]
    for _ in range(rounds):
        if windows.sum() > capacity:
            windows = np.maximum(windows * cut[0] - cut[1], 1.0)
        else:
            windows = windows * (1 + add[1]) + add[0]
        history.append(windows)
    return np.array(history)


# ANCHOR_END: aimd


# ANCHOR: reno
def reno(rounds: int, losses=(), timeouts=(), threshold: float = 64):
    """TCP Reno's window, round trip by round trip.

    Slow start doubles the window up to the threshold; above it the window grows by one. A
    loss seen from repeated acknowledgements halves it; a timeout starts again from one.
    """
    window, history = 1.0, []
    for i in range(rounds):
        history.append(window)
        if i in timeouts:
            threshold, window = max(window / 2, 2), 1.0
        elif i in losses:
            threshold = window = max(window / 2, 2)
        elif window < threshold:
            window = min(2 * window, threshold)
        else:
            window += 1
    return history


def mathis_throughput(packet_bits: float, round_trip: float, loss: float) -> float:
    """Bits a second of a long Reno flow that loses packets at random with this chance."""
    return packet_bits / round_trip * float(np.sqrt(3 / (2 * loss)))


# ANCHOR_END: reno
