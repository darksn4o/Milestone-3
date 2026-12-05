"""Build the adjacency graph from zones and connections."""

from typing import Iterable

from models import Connection, Zone

from .weights import _zone_weight


def build_graph(
    zones: dict[str, Zone],
    connections: Iterable[Connection],
) -> dict[str, list[tuple[str, int]]]:
    """Build an adjacency map that excludes blocked zones.

    Args:
        zones: All zones of the map, keyed by name.
        connections: Bidirectional links between zones.

    Returns:
        Zone name to a list of ``(neighbour, weight)`` pairs.  Blocked
        zones are omitted entirely, so they can neither be selected as
        a destination nor crossed through.
    """
    graph: dict[str, list[tuple[str, int]]] = {
        zone.name: []
        for zone in zones.values()
        if zone.zone_type != "blocked"
    }
    for connection in connections:
        if connection.a not in graph or connection.b not in graph:
            continue
        weight_a = _zone_weight(zones[connection.a].zone_type)
        weight_b = _zone_weight(zones[connection.b].zone_type)
        graph[connection.a].append((connection.b, weight_b))
        graph[connection.b].append((connection.a, weight_a))
    return graph


def _subgraph(
    graph: dict[str, list[tuple[str, int]]],
    removed_nodes: set[str],
    removed_edges: set[tuple[str, str]],
) -> dict[str, list[tuple[str, int]]]:
    """Copy a graph without the given nodes and directed edges.

    Args:
        graph: Original adjacency map.
        removed_nodes: Zone names to drop entirely.
        removed_edges: Directed ``(from, to)`` edges to drop.

    Returns:
        A new adjacency map usable with :func:`shortest_path`.
    """
    result: dict[str, list[tuple[str, int]]] = {}
    for node, edges in graph.items():
        if node in removed_nodes:
            continue
        result[node] = [
            (neighbour, weight)
            for neighbour, weight in edges
            if neighbour not in removed_nodes
            and (node, neighbour) not in removed_edges
        ]
    return result
