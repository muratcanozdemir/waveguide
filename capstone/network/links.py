"""The network: nodes joined by links that queue, lose, retry and can be cut.

Time runs from event to event. A packet waits its turn at a link, takes 1/rate seconds to
send, may be lost and sent again, and arrives a propagation delay later at the next node,
which looks up where it goes.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from itertools import count

from stage19_routing.signals import dijkstra, path

from network.queues import QUEUES

ACK_SIZE = 0.05  # an acknowledgement, as a part of a data packet


class Clock:
    """What happens next, in order of time."""

    def __init__(self):
        self.now = 0.0
        self._events: list = []
        self._order = count()

    def after(self, delay: float, action, *args):
        heapq.heappush(self._events, (self.now + delay, next(self._order), action, args))

    def run(self, until: float):
        while self._events and self._events[0][0] <= until:
            self.now, _, action, args = heapq.heappop(self._events)
            action(*args)
        self.now = until


@dataclass
class Packet:
    flow: int
    number: int  # of the data packet, or the next one expected, in an acknowledgement
    source: str
    destination: str
    ack: bool = False
    sent: float = 0.0  # when the data left its source
    copy: bool = False  # sent before, so its round trip says nothing

    @property
    def size(self) -> float:
        return ACK_SIZE if self.ack else 1.0


@dataclass(frozen=True)
class Spec:
    a: str
    b: str
    rate: float  # packets a second
    delay: float  # seconds
    places: int = 30  # packets that may wait, counting the one being sent
    lossy: bool = False  # a radio link, say, that loses some of what it is given


class Direction:
    """One way along a link: a queue and a transmitter."""

    def __init__(self, network, spec: Spec, to: str):
        self.network, self.spec, self.to = network, spec, to
        # The one being sent takes one of the places.
        self.waiting = QUEUES[network.discipline](spec.places - 1, network.rng)
        self.sending: Packet | None = None
        self.up = True

    def __len__(self):
        """Packets here, counting the one being sent."""
        return len(self.waiting) + (self.sending is not None)

    def take(self, packet: Packet):
        if not self.up:
            self.network.count["lost on a cut link"] += 1
        elif self.sending is None:
            self.sending = packet
            self._start(0)
        elif self.waiting.add(packet) is not None:
            self.network.count["dropped at a queue"] += 1

    def _start(self, tries: int):
        self.network.clock.after(self.sending.size / self.spec.rate, self._finish, tries)

    # ANCHOR: retry
    def _finish(self, tries: int):
        net, packet = self.network, self.sending
        lost = self.spec.lossy and net.rng.random() < net.loss * packet.size
        if lost and tries < net.retries and self.up:
            net.count["sent again by a link"] += 1
            self._start(tries + 1)  # stop and wait: nothing else goes until this one does
            return
        if not self.up:
            net.count["lost on a cut link"] += 1
        elif lost:
            net.count["lost on the air"] += 1
        else:
            net.clock.after(self.spec.delay, net.arrive, packet, self.to)
        self.sending = self.waiting.take() if len(self.waiting) else None
        if self.sending is not None:
            self._start(0)

    # ANCHOR_END: retry


class Network:
    def __init__(self, specs, rng, loss: float = 0.0, retries: int = 0, discipline: str = "tail"):
        if discipline not in QUEUES:
            raise ValueError(f"discipline must be one of {', '.join(QUEUES)}")
        self.clock, self.rng = Clock(), rng
        self.loss, self.retries, self.discipline = loss, retries, discipline
        self.directions = {}
        for s in specs:
            self.directions[s.a, s.b] = Direction(self, s, s.b)
            self.directions[s.b, s.a] = Direction(self, s, s.a)
        self.hosts: dict = {}
        self.count = dict.fromkeys(
            ("dropped at a queue", "lost on the air", "lost on a cut link", "sent again by a link"), 0
        )
        self.tables: dict = {}
        self.route()

    # ANCHOR: route
    def route(self):
        """Every node's next hop to every other, over the links that are up."""
        graph: dict = {}
        for (a, b), way in self.directions.items():
            graph.setdefault(a, {})
            if way.up:
                graph[a][b] = way.spec.delay + 1 / way.spec.rate
        self.tables = {}
        for node in graph:
            _, previous = dijkstra(graph, node)
            self.tables[node] = {to: route[1] for to in graph if len(route := path(previous, node, to)) > 1}

    def cut(self, a: str, b: str, noticed_after: float):
        """Break a link now; the routers find out and go round it a little later."""
        for way in (self.directions[a, b], self.directions[b, a]):
            way.up = False
        self.clock.after(noticed_after, self.route)

    # ANCHOR_END: route

    def arrive(self, packet: Packet, node: str):
        if node == packet.destination:
            self.hosts[node, packet.flow].receive(packet)
        else:
            self.arrive_from(packet, node)

    def arrive_from(self, packet: Packet, node: str):
        """Send a packet on from a node, towards its destination."""
        hop = self.tables[node].get(packet.destination)
        if hop is None:
            self.count["lost on a cut link"] += 1
        else:
            self.directions[node, hop].take(packet)
