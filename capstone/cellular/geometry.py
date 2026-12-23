"""Hexagonal cells on a surface that wraps round, so that no cell is at an edge.

Positions are complex numbers in units of the cell radius. Cell (i, j) is at i a1 + j a2, and
the whole side x side rhombus of cells repeats in every direction.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np
from stage17_mimo_cellular.signals import reuse_distance

A1 = np.sqrt(3)  # from a cell to one neighbour, and A2 to another, 60 degrees round
A2 = np.sqrt(3) * np.exp(1j * np.pi / 3)


@dataclass(frozen=True)
class Layout:
    reuse: int = 1  # cells in a cluster, each with its own share of the spectrum
    side: int = 0  # cells along one side of the rhombus; 0 picks one that the reuse fits

    def __post_init__(self):
        if self.reuse not in (1, 3, 4, 7):
            raise ValueError("reuse must be 1, 3, 4 or 7")
        side = self.side or (7 if self.reuse == 7 else 6)
        if side % {1: 1, 3: 3, 4: 2, 7: 7}[self.reuse]:
            raise ValueError(f"a side of {side} does not fit a reuse of {self.reuse}")
        object.__setattr__(self, "side", side)

    @property
    def cells(self) -> int:
        return self.side**2

    @cached_property
    def index(self):
        """(i, j) of every cell."""
        return np.array([(i, j) for i in range(self.side) for j in range(self.side)])

    @cached_property
    def centres(self):
        i, j = self.index.T
        return i * A1 + j * A2

    # ANCHOR: layout
    @cached_property
    def group(self):
        """Which share of the spectrum each cell uses."""
        i, j = self.index.T
        if self.reuse == 4:
            return i % 2 + 2 * (j % 2)
        return (i + {1: 0, 3: 2, 7: 5}[self.reuse] * j) % self.reuse

    def distance(self, points):
        """From each point to each cell, the shortest way round: (points x cells)."""
        points = np.atleast_1d(points)
        shifts = np.array([a * A1 + b * A2 for a in (-1, 0, 1) for b in (-1, 0, 1)]) * self.side
        away = points[:, None, None] - self.centres[None, :, None] + shifts[None, None, :]
        return np.abs(away).min(axis=2)

    # ANCHOR_END: layout

    def neighbours(self) -> dict:
        """The cells too close to each cell to use the same channel at the same time."""
        limit = reuse_distance(1.0, self.reuse) if self.reuse > 1 else 2.0
        apart = self.distance(self.centres)
        return {
            c: [int(o) for o in np.flatnonzero(apart[c] < limit - 1e-9) if o != c] for c in range(self.cells)
        }

    def random_points(self, n: int, rng):
        """Points spread evenly over the whole surface."""
        return self.side * (rng.random(n) * A1 + rng.random(n) * A2)
