"""What a router does with the packets that wait: three disciplines.

Each holds packets until the link can take them. add() returns False, or a packet it has
pushed out, when there is no room; take() gives the one to send next.
"""

from __future__ import annotations

from collections import deque

DISCIPLINES = ("tail", "early", "fair")


# ANCHOR: queues
class DropTail:
    """One line, first come first served. A packet that finds it full is lost."""

    def __init__(self, places: int, rng):
        self.places, self.line = places, deque()

    def __len__(self):
        return len(self.line)

    def add(self, packet):
        """The packet that had to be dropped, or None."""
        if len(self.line) >= self.places:
            return packet
        self.line.append(packet)
        return None

    def take(self):
        return self.line.popleft()


class EarlyDrop(DropTail):
    """Random early detection: drop a few before the line is full, more as it grows.

    It goes by the queue's average length, so that a short burst passes. A sender that slows
    on loss then does so before there is a long queue for everyone to wait in.
    """

    def __init__(self, places: int, rng):
        super().__init__(places, rng)
        self.rng, self.average = rng, 0.0
        # Packets. A larger buffer is room for longer bursts, not for a longer standing queue,
        # so past a point the thresholds stay where they are.
        self.low, self.high = min(places / 6, 5), min(places / 2, 15)
        self.most = 0.1  # the chance of a drop when the average reaches high

    def add(self, packet):
        self.average += 0.02 * (len(self.line) - self.average)
        chance = self.most * (self.average - self.low) / (self.high - self.low)
        if self.average > self.high or (chance > 0 and self.rng.random() < chance):
            return packet
        return super().add(packet)


class Fair:
    """A line for each flow, served in turn. When all the room is taken, the longest loses."""

    def __init__(self, places: int, rng):
        self.places, self.lines, self.size = places, {}, 0

    def __len__(self):
        return self.size

    def add(self, packet):
        self.lines.setdefault((packet.flow, packet.ack), deque()).append(packet)
        self.size += 1
        if self.size <= self.places:
            return None
        longest = max(self.lines, key=lambda flow: len(self.lines[flow]))
        dropped = self.lines[longest].pop()
        self.size -= 1
        if not self.lines[longest]:
            del self.lines[longest]
        return dropped

    def take(self):
        # A dictionary keeps the order of insertion: serve the first, and put it at the back.
        flow = next(iter(self.lines))
        line = self.lines.pop(flow)
        packet = line.popleft()
        if line:
            self.lines[flow] = line
        self.size -= 1
        return packet


# ANCHOR_END: queues

QUEUES = {"tail": DropTail, "early": EarlyDrop, "fair": Fair}
