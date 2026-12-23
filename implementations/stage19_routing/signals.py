"""Stage 19 — finding a way through a network: shortest paths and forwarding tables.

A network is a dict from each node to its neighbours and the cost of the link to each:
{"A": {"B": 1}, "B": {"A": 1}}.
"""

from __future__ import annotations

import heapq
import ipaddress

INFINITY = 16  # the distance that RIP calls unreachable


def network(links) -> dict:
    """A two-way network from (node, node, cost) triples."""
    graph: dict = {}
    for a, b, cost in links:
        graph.setdefault(a, {})[b] = cost
        graph.setdefault(b, {})[a] = cost
    return graph


# ANCHOR: dijkstra
def dijkstra(graph: dict, source):
    """Link state: knowing every link, settle the nodes nearest first.

    Returns (distance, previous), where previous[n] is the node before n on its best path.
    Costs must not be negative.
    """
    distance, previous = {source: 0}, {}
    waiting = [(0, source)]
    settled = set()
    while waiting:
        so_far, node = heapq.heappop(waiting)
        if node in settled:
            continue
        settled.add(node)
        for neighbour, cost in graph[node].items():
            if so_far + cost < distance.get(neighbour, float("inf")):
                distance[neighbour] = so_far + cost
                previous[neighbour] = node
                heapq.heappush(waiting, (so_far + cost, neighbour))
    return distance, previous


def path(previous: dict, source, destination) -> list:
    """The nodes from source to destination, or [] if there is no way."""
    route = [destination]
    while route[-1] != source:
        if route[-1] not in previous:
            return []
        route.append(previous[route[-1]])
    return route[::-1]


# ANCHOR_END: dijkstra


# ANCHOR: vector
def exchange(graph: dict, tables: dict, split_horizon: bool = False) -> dict:
    """One round of distance vector routing: every node hears its neighbours' tables.

    tables[node][destination] is (distance, next hop). A node knows nothing but its own links
    and what its neighbours say. With split_horizon a neighbour does not offer a route back
    to the node it goes through.
    """
    new = {}
    for node, links in graph.items():
        best = {node: (0, node)}
        for neighbour, cost in links.items():
            for destination, (distance, via) in tables.get(neighbour, {}).items():
                if destination == node or (split_horizon and via == node):
                    continue
                total = min(cost + distance, INFINITY)
                if total < best.get(destination, (INFINITY + 1, None))[0]:
                    best[destination] = (total, neighbour)
        new[node] = best
    return new


def distance_vector(graph: dict, tables: dict | None = None, split_horizon: bool = False):
    """Exchange until nothing changes. Returns the tables after each round."""
    tables = tables or {node: {node: (0, node)} for node in graph}
    history = []
    for _ in range(10 * INFINITY):
        new = exchange(graph, tables, split_horizon)
        if new == tables:
            return history
        history.append(new)
        tables = new
    raise RuntimeError("the tables did not settle")


# ANCHOR_END: vector


# ANCHOR: prefix
def longest_prefix(table: dict[str, str], address: str) -> str | None:
    """The next hop of the most specific prefix that holds the address."""
    target = ipaddress.ip_address(address)
    best, hop = -1, None
    for prefix, next_hop in table.items():
        block = ipaddress.ip_network(prefix)
        if target in block and block.prefixlen > best:
            best, hop = block.prefixlen, next_hop
    return hop


# ANCHOR_END: prefix
