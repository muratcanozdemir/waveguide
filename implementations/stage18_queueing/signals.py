"""Stage 18 — waiting in line: the queues inside every router and link.

Rates are in arrivals or packets per second and times in seconds. rho is the load: the
arrival rate over the service rate, the fraction of time a single server is busy.
"""

from __future__ import annotations

import numpy as np


# ANCHOR: formulas
def mm1(arrivals: float, service: float) -> dict[str, float]:
    """Poisson arrivals, exponential service times, one server and room for everyone."""
    rho = arrivals / service
    if not rho < 1:
        raise ValueError("the queue grows without end unless arrivals are slower than service")
    time = 1 / (service - arrivals)  # waiting and being served
    return {
        "load": rho,
        "number": arrivals * time,  # Little's law
        "time": time,
        "waiting": time - 1 / service,
    }


def mg1_waiting(arrivals: float, mean: float, variance: float) -> float:
    """Pollaczek and Khinchine's mean wait, for service times of any distribution."""
    rho = arrivals * mean
    if not rho < 1:
        raise ValueError("the load must be below 1")
    return arrivals * (variance + mean**2) / (2 * (1 - rho))


def mm1k_probabilities(rho: float, places: int) -> np.ndarray:
    """The chance of each number present, 0 to places, when there is no room for more."""
    weights = rho ** np.arange(places + 1, dtype=float)
    return weights / weights.sum()


def mm1k_loss(rho: float, places: int) -> float:
    """The fraction of arrivals that find no room, which is the chance the queue is full."""
    return float(mm1k_probabilities(rho, places)[-1])


# ANCHOR_END: formulas


# ANCHOR: simulate
def simulate_queue(arrival_times, service_times, places: int | None = None):
    """One server taking packets in turn, with room for `places` including the one in service.

    Returns (departures, kept): when each packet leaves, nan if it was turned away.
    """
    departures = np.full(len(arrival_times), np.nan)
    present: list[float] = []  # departure times of those still here, oldest first
    free_at = 0.0
    for i, (arrival, work) in enumerate(zip(arrival_times, service_times, strict=True)):
        while present and present[0] <= arrival:
            present.pop(0)
        if places is not None and len(present) >= places:
            continue
        free_at = max(free_at, arrival) + work
        present.append(free_at)
        departures[i] = free_at
    return departures, ~np.isnan(departures)


# ANCHOR_END: simulate


def poisson_arrivals(rate: float, count: int, rng) -> np.ndarray:
    return np.cumsum(rng.exponential(1 / rate, count))
