import numpy as np
import pytest
from stage19_routing.signals import (
    INFINITY,
    dijkstra,
    distance_vector,
    longest_prefix,
    network,
    path,
)


def random_network(seed, nodes=12):
    rng = np.random.default_rng(seed)
    links = [(i, int(rng.integers(i)), int(rng.integers(1, 4))) for i in range(1, nodes)]
    links += [(int(a), int(b), 2) for a, b in rng.integers(nodes, size=(8, 2)) if a != b]
    return network(links)


@pytest.mark.parametrize("seed", range(5))
def test_link_state_and_distance_vector_find_the_same_distances(seed):
    graph = random_network(seed)
    tables = distance_vector(graph)[-1]
    for source in graph:
        distance, previous = dijkstra(graph, source)
        assert {n: d for n, (d, _) in tables[source].items()} == distance
        for destination in graph:
            route = path(previous, source, destination)
            assert sum(graph[a][b] for a, b in zip(route, route[1:], strict=False)) == distance[destination]


def test_no_way_is_an_empty_path():
    graph = {"A": {}, "B": {}}
    assert path(dijkstra(graph, "A")[1], "A", "B") == []


def test_a_cut_line_counts_to_infinity_unless_the_horizon_is_split():
    before = distance_vector(network([("A", "B", 1), ("B", "C", 1)]))[-1]
    after = {"A": {"B": 1}, "B": {"A": 1}, "C": {}}
    slow = distance_vector(after, before)
    assert [t["B"]["C"][0] for t in slow[:4]] == [3, 3, 5, 5]
    assert slow[-1]["A"]["C"][0] == INFINITY
    quick = distance_vector(after, before, split_horizon=True)
    assert len(quick) == 2 and "C" not in quick[-1]["A"]


def test_the_longest_prefix_wins():
    table = {"0.0.0.0/0": "W", "10.0.0.0/8": "X", "10.1.0.0/16": "Y", "10.1.2.0/24": "Z"}
    got = [longest_prefix(table, a) for a in ("10.1.2.9", "10.1.3.4", "10.2.0.1", "192.0.2.1")]
    assert got == ["Z", "Y", "X", "W"]
    assert longest_prefix({"10.0.0.0/8": "X"}, "11.0.0.1") is None
