"""Received power, interference and handoff, on a Layout."""

from __future__ import annotations

import numpy as np
from stage09_propagation.signals import correlated_shadowing_db
from stage16_mimo_cellular.signals import handoffs

from cellular.geometry import Layout

# A terminal at the corner of an isolated cell receives this much over its noise.
EDGE_SNR_DB = 20.0


# ANCHOR: sinr
def received_db(layout: Layout, points, exponent: float = 4.0, shadowing=0.0):
    """Power from every base station at every point, in dB over the terminal's noise."""
    distance = np.maximum(layout.distance(points), 0.05)
    return EDGE_SNR_DB - 10 * exponent * np.log10(distance) + shadowing


def sinr_db(layout: Layout, rx_db):
    """Each point's serving cell (the strongest) and its signal over interference and noise.

    Every base station is transmitting, and only those in the server's group interfere.
    """
    power = 10 ** (np.asarray(rx_db) / 10)
    server = power.argmax(axis=1)
    signal = power[np.arange(len(power)), server]
    same = layout.group[None, :] == layout.group[server][:, None]
    interference = np.sum(power * same, axis=1) - signal
    return server, 10 * np.log10(signal / (interference + 1))


# ANCHOR_END: sinr


def drop_users(layout: Layout, n: int, rng, exponent: float = 4.0, shadow_db: float = 8.0):
    """n users anywhere, each with its own shadowing to every station: (server, SINR in dB)."""
    shadowing = shadow_db * rng.standard_normal((n, layout.cells))
    return sinr_db(layout, received_db(layout, layout.random_points(n, rng), exponent, shadowing))


# ANCHOR: walk
def walk(
    layout: Layout,
    rng,
    hysteresis_db,
    walkers: int = 50,
    steps: int = 400,
    step: float = 0.05,
    shadow_db: float = 6.0,
    decorrelation: float = 0.5,
):
    """Move users in straight lines and hand them over. One result for each hysteresis.

    Returns {hysteresis: (handoffs per cell radius travelled, share that go straight back,
    mean dB by which the serving station is weaker than the best)}.
    """
    totals = {h: np.zeros(3) for h in hysteresis_db}
    for _ in range(walkers):
        start = layout.random_points(1, rng)[0]
        path = start + step * np.arange(steps) * np.exp(2j * np.pi * rng.random())
        travelled = step * np.arange(steps)
        near = np.flatnonzero(layout.distance(path).min(axis=0) < 3)
        shadowing = np.stack(
            [correlated_shadowing_db(travelled, shadow_db, decorrelation, rng) for _ in near], axis=1
        )
        rx = EDGE_SNR_DB - 40 * np.log10(np.maximum(layout.distance(path)[:, near], 0.05)) + shadowing
        for h in hysteresis_db:
            serving = handoffs(rx.T, h)
            changes = np.flatnonzero(np.diff(serving)) + 1
            back = sum(serving[t] == serving[changes[n - 1] - 1] for n, t in enumerate(changes) if n)
            loss = np.mean(rx.max(axis=1) - rx[np.arange(steps), serving])
            totals[h] += (len(changes), back, loss)
    distance = walkers * step * (steps - 1)
    return {h: (n / distance, back / max(n, 1), loss / walkers) for h, (n, back, loss) in totals.items()}


# ANCHOR_END: walk
