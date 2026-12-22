"""Calls that arrive, last a while, move between cells and end: who is refused, who is cut off."""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np
from stage12_mimo_cellular.signals import assign_channel

from cellular.geometry import Layout


@dataclass
class Calls:
    offered: int = 0
    blocked: int = 0  # new calls refused
    moves: int = 0
    dropped: int = 0  # calls cut off on moving to a full cell

    @property
    def blocking(self) -> float:
        return self.blocked / max(self.offered, 1)

    @property
    def dropping(self) -> float:
        return self.dropped / max(self.moves, 1)


# ANCHOR: calls
def simulate_calls(
    layout: Layout,
    traffic,
    channels: int,
    rng,
    scheme: str = "fixed",
    arrivals: int = 100_000,
    move_rate: float = 0.0,
    guard: int = 0,
) -> Calls:
    """traffic is the offered erlangs of each cell (or one number for all).

    'fixed' gives each cell channels // reuse of its own. 'dynamic' lets a cell take any of
    the channels that no neighbour is using. A call lasts 1 time unit on average, and moves to
    a neighbouring cell at move_rate per unit. guard channels of a cell are kept for calls
    that move in.
    """
    if scheme not in ("fixed", "dynamic"):
        raise ValueError(f"unknown scheme {scheme!r}")
    traffic = np.broadcast_to(np.asarray(traffic, dtype=float), layout.cells)
    neighbours = layout.neighbours()
    adjacent = [np.flatnonzero((d > 0.1) & (d < 2.0)) for d in layout.distance(layout.centres)]
    own = channels // layout.reuse
    in_use: dict[int, set] = {}
    result = Calls()

    def take(cell: int, moving: bool):
        held = in_use.setdefault(cell, set())
        kept_back = 0 if moving else guard
        if scheme == "fixed":
            if len(held) >= own - kept_back:
                return None
            channel = min(set(range(own)) - held)
            held.add(channel)
            return channel
        busy = set().union(held, *(in_use.get(c, set()) for c in neighbours[cell]))
        if channels - len(busy) <= kept_back:
            return None
        return assign_channel(cell, in_use, neighbours, channels)

    total_rate = traffic.sum()
    share = np.cumsum(traffic) / total_rate
    leaving = 1 + move_rate  # a call leaves its cell by ending or by moving
    active: list = []  # (when, order, cell, channel)
    now, order = 0.0, 0

    def hold(cell, channel):
        nonlocal order
        order += 1
        heapq.heappush(active, (now + rng.exponential(1 / leaving), order, cell, channel))

    next_arrival = rng.exponential(1 / total_rate)
    while result.offered < arrivals:
        if active and active[0][0] < next_arrival:
            now, _, cell, channel = heapq.heappop(active)
            in_use[cell].discard(channel)
            if rng.random() < move_rate / leaving:
                target = int(rng.choice(adjacent[cell]))
                result.moves += 1
                got = take(target, moving=True)
                if got is None:
                    result.dropped += 1
                else:
                    hold(target, got)
            continue
        now = next_arrival
        next_arrival = now + rng.exponential(1 / total_rate)
        cell = int(np.searchsorted(share, rng.random(), "right"))
        result.offered += 1
        channel = take(cell, moving=False)
        if channel is None:
            result.blocked += 1
        else:
            hold(cell, channel)
    return result


# ANCHOR_END: calls
