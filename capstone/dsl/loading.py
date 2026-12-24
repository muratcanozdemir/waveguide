"""How many bits each tone carries, and with how much power."""

from __future__ import annotations

import heapq

import numpy as np

MOST = 15  # bits on a tone, as in ADSL2+


def gap(gap_db: float):
    """How far above Shannon's need a tone's SNR must be, as a ratio."""
    return 10 ** (gap_db / 10)


# ANCHOR: greedy
def load(gain, gap_db: float, budget: float, most_power):
    """Put bits where they cost least, until the power runs out (Levin and Campello).

    gain is each tone's SNR per watt. A tone with b bits needs (2^b - 1) gap / gain watts, so
    one more bit costs 2^b gap / gain. Tones with 1 bit are not used. Returns bits and watts.
    """
    gain = np.asarray(gain, float)
    most_power = np.broadcast_to(most_power, gain.shape)
    unit = gap(gap_db) / np.maximum(gain, 1e-30)
    bits = np.zeros(len(gain), int)
    # The first step takes a tone from nothing to 2 bits.
    queue = [(3 * u / 2, i, 3 * u) for i, u in enumerate(unit)]
    heapq.heapify(queue)
    spent = 0.0
    while queue:
        _, i, cost = heapq.heappop(queue)
        step = 1 if bits[i] else 2
        total = (2.0 ** (bits[i] + step) - 1) * unit[i]
        if total > most_power[i] or spent + cost > budget:
            continue
        bits[i] += step
        spent += cost
        if bits[i] < MOST:
            next_cost = 2.0 ** bits[i] * unit[i]
            heapq.heappush(queue, (next_cost, i, next_cost))
    return bits, (2.0**bits - 1) * unit


# ANCHOR_END: greedy


def evenly(gain, gap_db: float, budget: float, most_power, bits: int):
    """The same constellation on every tone that can carry it, the power shared equally."""
    gain = np.asarray(gain, float)
    needs = gap(gap_db) * (2**bits - 1) / np.maximum(gain, 1e-30)
    order = np.argsort(needs)
    # Use the most tones for which an equal share of the power still serves the worst of them.
    share = np.minimum(budget / np.arange(1, len(gain) + 1), most_power)
    used = np.flatnonzero(needs[order] <= share)
    on, power = np.zeros(len(gain), int), np.zeros(len(gain))
    if len(used):
        count = used[-1] + 1
        on[order[:count]], power[order[:count]] = bits, share[count - 1]
    return on, power


# ANCHOR: swap
def swap(bits, power, gain, gap_db: float, budget: float, most_power, bad):
    """Move the bits of tones that have gone bad to tones with room, keeping the rate.

    gain is as measured now. The tones named in bad are emptied; the others keep their power
    unless bits are added to them.
    """
    bits, power = bits.copy(), power.copy()
    lost = int(bits[bad].sum())
    bits[bad], power[bad] = 0, 0.0
    unit = gap(gap_db) / np.maximum(gain, 1e-30)
    usable = np.ones(len(bits), bool)
    usable[bad] = False
    while lost > 0:
        step = np.where(bits, 1, 2)
        total = (2.0 ** (bits + step) - 1) * unit
        extra = np.maximum(total - power, 0)
        cost = extra / step
        too_much = (total > most_power) | (power.sum() + extra > budget) | (bits + step > MOST)
        cost[~usable | too_much] = np.inf
        best = int(np.argmin(cost))
        if not np.isfinite(cost[best]):
            break  # no room left: the rate has to fall
        bits[best] += step[best]
        power[best] = max(total[best], power[best])
        lost -= step[best]
    return bits, power


# ANCHOR_END: swap
