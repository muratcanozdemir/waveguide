"""The last hop: a base station that shares one radio channel between several phones.

It stands in the network capstone's place for a link, so that routers, queues and TCP above it
neither know nor care that it is a radio.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np
from adaptive.link import TABLE
from network.links import Packet
from network.queues import DropTail
from stage09_propagation.signals import fading_process

SLOT = 0.001  # seconds
SYMBOLS = 2400  # in a slot
PACKET_BITS = 12_000  # a packet of size 1
REPORT = 5  # slots from measuring the channel to using the measurement
SCHEDULERS = ("round robin", "best channel", "proportional fair")


# ANCHOR: channel
def signal(seconds: float, mean_db: float, speed_kmh: float, rng, tunnel=None):
    """The signal to noise ratio of a moving phone, dB, slot by slot, with Rayleigh fading.

    tunnel: (from, to) in seconds, during which the signal is 35 dB weaker.
    """
    t = np.arange(int(round(seconds / SLOT))) * SLOT
    doppler = speed_kmh / 3.6 * 2e9 / 3e8  # at 2 GHz
    gain = np.abs(fading_process(t, doppler, rng, k_factor=1.0)) ** 2
    level = mean_db + 10 * np.log10(gain + 1e-6)
    if tunnel:
        level[(t >= tunnel[0]) & (t < tunnel[1])] -= 35
    return level


# ANCHOR_END: channel


# ANCHOR: blocks
def scheme_for(report_db: float):
    """The fastest scheme of the adaptive link that the reported signal supports."""
    fitting = [s for s in TABLE if s.needs_db <= report_db]
    return fitting[-1] if fitting else TABLE[0]


def failure(snr_db: float, needs_db: float) -> float:
    """The chance a block is lost: 1 in 10 at the scheme's threshold, falling steeply above it.

    A curve fitted to what the adaptive link measures, in place of decoding every block.
    """
    return 1 / (1 + 9 * np.exp(np.clip((snr_db - needs_db) / 0.35, -50, 50)))


# ANCHOR_END: blocks


@dataclass
class Block:
    needs_db: float
    pieces: list  # (packet, whether this block holds the last of it)
    energy: float = 0.0  # signal to noise, summed over the tries
    tries: int = 0
    ready: int = 0  # the slot from which it may be sent again


class Radio:
    """A link direction whose speed is whatever the channel and the scheduler give this phone."""

    def __init__(
        self,
        network,
        spec,
        to: str,
        channels,
        scheduler: str = "proportional fair",
        attempts: int = 4,
        priority: bool = True,
        places: int = 60,
    ):
        """channels: the signal of every phone, slot by slot; ours is the first."""
        if scheduler not in SCHEDULERS:
            raise ValueError(f"scheduler must be one of {', '.join(SCHEDULERS)}")
        self.network, self.spec, self.to, self.up = network, spec, to, True
        self.channels, self.scheduler = channels, scheduler
        self.attempts, self.priority = attempts, priority
        self.data = DropTail(places, network.rng)
        self.urgent: deque = deque()
        self.block: Block | None = None
        self.begun: tuple | None = None  # a packet partly sent, and the bits still to go
        self.average = np.ones(len(channels))  # bits a slot each phone has had lately
        self.turn = 0
        self.slot = 0
        self.history: list[int] = []  # who was served in each slot
        network.clock.after(SLOT, self._slot)

    def __len__(self):
        return len(self.data) + len(self.urgent)

    def take(self, packet: Packet):
        if self.priority and packet.flow != 0:
            self.urgent.append(packet)
        elif self.data.add(packet) is not None:
            self.network.count["dropped at a queue"] += 1

    # ANCHOR: schedule
    def _choose(self, rates):
        """Which phone gets this slot. Ours only asks when it has something waiting."""
        ours = self.slot >= self.block.ready if self.block else bool(len(self) or self.begun)
        eligible = [i for i in range(len(rates)) if i > 0 or ours]
        if not eligible:
            return None
        if self.scheduler == "round robin":
            chosen = min(eligible, key=lambda i: (i - self.turn) % len(rates))
            self.turn = chosen + 1
            return chosen
        if self.scheduler == "best channel":
            return max(eligible, key=lambda i: rates[i])
        return max(eligible, key=lambda i: rates[i] / self.average[i])

    # ANCHOR_END: schedule

    def _fill(self, needs_db: float, bits: int) -> Block:
        """Take as many waiting bits as fit: the rest of a packet begun, voice, then data."""
        pieces, room = [], bits
        while room > 0:
            if self.begun:
                packet, remaining = self.begun
                self.begun = None
            elif self.urgent or len(self.data):
                packet = self.urgent.popleft() if self.urgent else self.data.take()
                remaining = int(packet.size * PACKET_BITS)
            else:
                break
            here = min(room, remaining)
            pieces.append((packet, here == remaining))
            room -= here
            if here < remaining:
                self.begun = (packet, remaining - here)
        return Block(needs_db, pieces)

    def _slot(self):
        t = min(self.slot, self.channels.shape[1] - 1)
        reports = self.channels[:, max(t - REPORT, 0)]
        schemes = [scheme_for(r) for r in reports]
        # A phone that reports next to nothing is not sent anything.
        rates = [
            int(s.efficiency * SYMBOLS) if r >= TABLE[0].needs_db - 3 else 0
            for s, r in zip(schemes, reports, strict=True)
        ]
        chosen = self._choose(rates)
        self.average *= 0.99
        if chosen is not None:
            self.average[chosen] += 0.01 * rates[chosen]
            if chosen == 0 and rates[0]:
                self._send(self.channels[0, t], schemes[0], rates[0])
        self.history.append(-1 if chosen is None else chosen)
        self.slot += 1
        self.network.clock.after(SLOT, self._slot)

    # ANCHOR: retransmit
    def _send(self, snr_db: float, scheme, bits: int):
        """Send a block, or send the last one again: the receiver adds up what it hears."""
        if self.block is None:
            self.block = self._fill(scheme.needs_db, bits)
        block = self.block
        block.energy += 10 ** (snr_db / 10)
        block.tries += 1
        if self.network.rng.random() >= failure(10 * np.log10(block.energy), block.needs_db):
            for packet, last in block.pieces:
                if last:
                    self.network.clock.after(self.spec.delay, self.network.arrive, packet, self.to)
            self.block = None
        elif block.tries >= self.attempts:
            self.network.count["lost on the air"] += len(block.pieces)
            # A packet with a piece in a lost block is lost whole.
            if block.pieces and not block.pieces[-1][1]:
                self.begun = None
            self.block = None
        else:
            self.network.count["sent again by a link"] += 1
            block.ready = self.slot + 4  # the time it takes to hear that it failed

    # ANCHOR_END: retransmit
