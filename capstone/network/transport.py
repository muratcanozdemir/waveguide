"""The two ends of a flow: a sender that finds how fast it may go, and a receiver.

The receiver acknowledges every packet with the number of the next one it is missing. The
sender keeps a window of unacknowledged packets. "reno" grows it until packets are lost,
as TCP does; "delay" grows it only while the round trip shows no queue, as TCP Vegas does.
"""

from __future__ import annotations

from network.links import Network, Packet

LEAST_TIMEOUT = 0.2  # seconds
CONTROLS = ("reno", "delay", "none")


class Receiver:
    def __init__(self, network: Network, flow: int, node: str, peer: str):
        self.network, self.flow, self.node, self.peer = network, flow, node, peer
        self.expected = 0
        self.ahead: set[int] = set()
        self.arrivals: list[float] = []  # when each new packet, in order, was handed up
        network.hosts[node, flow] = self

    def receive(self, packet: Packet):
        if packet.number >= self.expected:
            self.ahead.add(packet.number)
        while self.expected in self.ahead:
            self.ahead.remove(self.expected)
            self.expected += 1
            self.arrivals.append(self.network.clock.now)
        reply = Packet(self.flow, self.expected, self.node, self.peer, True, packet.sent, packet.copy)
        self.network.arrive_from(reply, self.node)


class Sender:
    def __init__(self, network, flow, node, peer, control="reno", window=20.0):
        if control not in CONTROLS:
            raise ValueError(f"control must be one of {CONTROLS}")
        self.network, self.flow, self.node, self.peer = network, flow, node, peer
        self.control = control
        self.window = window if control == "none" else 2.0
        self.threshold = 64.0
        self.oldest = self.next = self.highest = 0
        self.repeats = 0
        self.recover = -1  # a loss is being repaired until this packet is acknowledged
        self.smooth = self.spread = None
        self.base = float("inf")  # the shortest round trip seen: no queues in it
        self.timeout = 1.0
        self.timer = 0
        self.trips: list[tuple[float, float]] = []  # (when, round trip)
        network.hosts[node, flow] = self

    def start(self):
        self._fill()
        self._arm()

    def _send(self, number: int):
        copy = number < self.highest
        self.highest = max(self.highest, number + 1)
        packet = Packet(self.flow, number, self.node, self.peer, False, self.network.clock.now, copy)
        self.network.arrive_from(packet, self.node)

    def _fill(self):
        while self.next < self.oldest + int(self.window):
            self._send(self.next)
            self.next += 1

    def _arm(self):
        self.timer += 1
        self.network.clock.after(self.timeout, self._expired, self.timer)

    def _measure(self, trip: float):
        if self.smooth is None:
            self.smooth, self.spread = trip, trip / 2
        else:
            self.spread = 0.75 * self.spread + 0.25 * abs(self.smooth - trip)
            self.smooth = 0.875 * self.smooth + 0.125 * trip
        self.timeout = max(self.smooth + 4 * self.spread, LEAST_TIMEOUT)
        self.base = min(self.base, trip)
        self.trips.append((self.network.clock.now, trip))

    # ANCHOR: control
    def _grow(self, trip: float | None):
        if self.control == "none":
            return
        slow_start = self.window < self.threshold
        if self.control == "delay" and trip is not None:
            waiting = self.window * (trip - self.base) / trip  # my packets in queues
            if slow_start and waiting > 1:
                self.threshold = self.window  # a queue is forming: stop doubling
            elif not slow_start:
                self.window += (1 if waiting < 2 else -1 if waiting > 4 else 0) / self.window
                return
        self.window += 1 if slow_start else 1 / self.window

    def receive(self, reply: Packet):
        if reply.number > self.oldest:
            trip = None
            if not reply.copy:
                trip = self.network.clock.now - reply.sent
                self._measure(trip)
            self.oldest = reply.number
            self.next = max(self.next, self.oldest)
            self.repeats = 0
            if self.oldest < self.recover:
                self._send(self.oldest)  # the next hole
            else:
                self._grow(trip)
            self._arm()
        elif reply.number == self.oldest:
            self.repeats += 1
            if self.repeats == 3 and self.oldest >= self.recover:
                if self.control != "none":
                    self.threshold = self.window = max(self.window / 2, 2.0)
                self.recover = self.highest
                self._send(self.oldest)
        self._fill()

    def _expired(self, timer: int):
        if timer != self.timer:
            return
        if self.control != "none":
            self.threshold = max(self.window / 2, 2.0)
            self.window = 1.0
        self.timeout = min(2 * self.timeout, 4.0)
        self.next = self.oldest
        self.repeats, self.recover = 0, -1
        self._fill()
        self._arm()

    # ANCHOR_END: control
