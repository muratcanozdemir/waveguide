"""The way from one telephone to the other: a radio hop, then a shared network.

A packet leaves every 20 ms. It crosses a noisy radio link with the OFDM modem, where a check
sequence catches damage, then waits in a router's queue among other traffic, and may be lost
in bursts on the way.
"""

from __future__ import annotations

import numpy as np
from channel import awgn
from ofdm.experiments import n0_for
from ofdm.modem import Config, receive, transmit
from stage15_link_reliability.signals import crc_append, crc_ok
from stage18_queueing.signals import poisson_arrivals, simulate_queue

PERIOD = 0.020  # seconds between packets
ROUTER = 1000.0  # packets a second the router sends
FIXED_DELAY = 0.040  # seconds of propagation and handling


# ANCHOR: radio
def over_radio(bits, ebn0_db: float, rng, config: Config | None = None):
    """The bits after the modem and the noise, or None if the check sequence fails.

    The check bits are sent inverted. Without that, a receiver that hears nothing and decodes
    all zeros finds that they check.
    """
    config = config or Config()
    frame = crc_append(np.asarray(bits, int))
    frame[-16:] ^= 1
    samples = transmit(frame, config)
    samples = np.concatenate([np.zeros(40), samples, np.zeros(40)])
    got = receive(awgn(samples, n0_for(ebn0_db, config), rng), len(frame), config).bits
    got = np.array(got, int)
    got[-16:] ^= 1
    return got[:-16] if crc_ok(got) else None


# ANCHOR_END: radio


# ANCHOR: network
def bursty_losses(count: int, loss: float, burst: float, rng):
    """Gilbert's model: a good and a bad state; in the bad one every packet is lost.

    loss is the fraction lost in the long run and burst the mean number lost in a row.
    """
    if not loss:
        return np.zeros(count, bool)
    if not loss < burst / (burst + 1):
        raise ValueError("bursts that short, with a packet between them, cannot lose so much")
    leave = 1 / burst
    enter = leave * loss / (1 - loss)
    bad = rng.random() < loss
    out = np.empty(count, bool)
    for i in range(count):
        out[i] = bad
        bad = rng.random() >= leave if bad else rng.random() < enter
    return out


def queueing_delays(count: int, load: float, rng, burst_size: int = 20):
    """Seconds each voice packet takes, sharing a router with traffic that comes in bursts.

    load is the fraction of the router's time the other traffic takes.
    """
    ours = np.arange(count) * PERIOD
    if load:
        end = count * PERIOD
        bursts = poisson_arrivals(load * ROUTER / burst_size, int(end * ROUTER / burst_size * 2) + 10, rng)
        theirs = np.repeat(bursts[bursts < end], burst_size)
    else:
        theirs = np.array([])
    times = np.concatenate([theirs, ours])
    order = np.argsort(times, kind="stable")
    departures, _ = simulate_queue(times[order], np.full(len(times), 1 / ROUTER))
    delays = np.empty(len(times))
    delays[order] = departures - times[order]
    return FIXED_DELAY + delays[len(theirs) :]


# ANCHOR_END: network
