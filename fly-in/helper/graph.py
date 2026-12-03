"""Graph construction and path finding for the Fly-in simulation.

Blocked zones are excluded from every graph built here, so no route
returned by this module can enter or cross a blocked zone.
"""

import heapq
from typing import Iterable

from helper.models import Connection, NoRouteError, Zone

# Pathfinding weights: entering a zone costs its turn cost scaled by
# 100, and priority zones get a small bonus so they are preferred when
# turn costs are otherwise equal.  Blocked zones never appear in a
# graph, so they need no weight here.
_NORMAL_WEIGHT = 100
_PRIORITY_WEIGHT = 99
_RESTRICTED_WEIGHT = 200

_INFINITY = 1 << 62


def _zone_weight(zone_type: str) -> int:
    """Return the pathfinding weight for entering a zone of this type.

    Args:
        zone_type: Zone type string from the map metadata.

    Returns:
        Weight proportional to the movement cost, lower is better.
    """
    weights = {
        "normal": _NORMAL_WEIGHT,
        "priority": _PRIORITY_WEIGHT,
        "restricted": _RESTRICTED_WEIGHT,
    }
    return weights.get(zone_type, _NORMAL_WEIGHT)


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


def shortest_path(
    graph: dict[str, list[tuple[str, int]]],
    start: str,
    end: str,
) -> list[str]:
    """Find the cheapest path between two zones with Dijkstra.

    Args:
        graph: Adjacency map as returned by :func:`build_graph`.
        start: Name of the zone to start from.
        end: Name of the zone to reach.

    Returns:
        The path as a list of zone names, endpoints included.

    Raises:
        NoRouteError: If either hub is unknown or no route connects
            them (for example a disconnected or fully blocked map).
    """
    if start not in graph or end not in graph:
        raise NoRouteError(start, end)
    previous = _dijkstra(graph, start, end)
    if end not in previous:
        raise NoRouteError(start, end)
    return _reconstruct(previous, end)


def _dijkstra(
    graph: dict[str, list[tuple[str, int]]],
    start: str,
    end: str,
) -> dict[str, str | None]:
    """Return the predecessor map of the cheapest route to ``end``.

    ``previous[zone]`` is the zone ``zone`` was reached from.  ``end``
    is present only when a route exists, so callers can test
    reachability with ``end in previous``.
    """
    distances: dict[str, int] = {start: 0}
    previous: dict[str, str | None] = {start: None}
    queue: list[tuple[int, str]] = [(0, start)]
    visited: set[str] = set()
    while queue:
        cost, node = heapq.heappop(queue)
        if node in visited:
            continue
        visited.add(node)
        if node == end:
            break
        for neighbour, weight in graph.get(node, []):
            if neighbour in visited:
                continue
            new_cost = cost + weight
            if new_cost < distances.get(neighbour, _INFINITY):
                distances[neighbour] = new_cost
                previous[neighbour] = node
                heapq.heappush(queue, (new_cost, neighbour))
    return previous


def _reconstruct(
    previous: dict[str, str | None],
    end: str,
) -> list[str]:
    """Walk the predecessor map backwards from ``end`` to the start."""
    path: list[str] = []
    current: str | None = end
    while current is not None:
        path.append(current)
        current = previous[current]
    path.reverse()
    return path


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


def _edge_weight(
    graph: dict[str, list[tuple[str, int]]],
    node: str,
    neighbour: str,
) -> int:
    """Return the weight of a directed edge known to exist.

    Args:
        graph: Adjacency map.
        node: Source zone name.
        neighbour: Destination zone name.

    Returns:
        The stored edge weight.

    Raises:
        RuntimeError: If the edge is missing, which indicates the path
            was not derived from this graph.
    """
    for candidate, weight in graph.get(node, []):
        if candidate == neighbour:
            return weight
    raise RuntimeError(f"Missing edge {node}-{neighbour} in graph")


def _path_cost(
    graph: dict[str, list[tuple[str, int]]],
    path: list[str],
) -> int:
    """Sum the edge weights along a path.

    Args:
        graph: Adjacency map the path was built from.
        path: Zone names in order.

    Returns:
        Total pathfinding weight.
    """
    total = 0
    for node, neighbour in zip(path, path[1:]):
        total += _edge_weight(graph, node, neighbour)
    return total


def k_shortest_paths(
    graph: dict[str, list[tuple[str, int]]],
    start: str,
    end: str,
    k: int,
) -> list[list[str]]:
    """Return up to ``k`` distinct cheapest paths (Yen's algorithm).

    The first path is the overall cheapest; later paths deviate from
    it as little as possible.  They are used to distribute drones over
    several routes instead of funneling everyone through one path.

    Args:
        graph: Adjacency map as returned by :func:`build_graph`.
        start: Name of the zone to start from.
        end: Name of the zone to reach.
        k: Maximum number of distinct paths to return.

    Returns:
        Paths ordered from cheapest to most expensive; at least one
        path when any route exists.

    Raises:
        NoRouteError: If no route connects ``start`` to ``end``.
    """
    if k <= 0:
        return []
    paths = [shortest_path(graph, start, end)]
    if k == 1 or len(paths[0]) < 2:
        return paths
    return _grow_paths(graph, end, k, paths)


def _grow_paths(
    graph: dict[str, list[tuple[str, int]]],
    end: str,
    k: int,
    paths: list[list[str]],
) -> list[list[str]]:
    """Grow ``paths`` with Yen's deviating candidates until it has ``k``.

    Args:
        graph: Adjacency map as returned by :func:`build_graph`.
        end: Name of the zone to reach.
        k: Maximum number of distinct paths to return.
        paths: Accepted paths so far, cheapest last.

    Returns:
        ``paths`` extended in place with the next cheapest candidates.
    """
    candidates: list[tuple[int, list[str]]] = []
    while len(paths) < k:
        _extend_candidates(graph, paths, paths[-1], end, candidates)
        if not candidates:
            break
        candidates.sort(key=lambda item: (item[0], item[1]))
        paths.append(candidates.pop(0)[1])
    return paths


def _extend_candidates(
    graph: dict[str, list[tuple[str, int]]],
    paths: list[list[str]],
    previous_path: list[str],
    end: str,
    candidates: list[tuple[int, list[str]]],
) -> None:
    """Append the paths that deviate from ``previous_path``.

    Candidates already listed in ``candidates`` and paths already
    accepted in ``paths`` are skipped, so every entry stays distinct.
    """
    for index in range(len(previous_path) - 1):
        root = previous_path[: index + 1]
        spur_node = root[-1]
        removed_nodes = set(root[:-1])
        removed_edges: set[tuple[str, str]] = set()
        for path in paths:
            if len(path) > index + 1 and path[: index + 1] == root:
                removed_edges.add((path[index], path[index + 1]))
        spur_graph = _subgraph(graph, removed_nodes, removed_edges)
        try:
            spur_path = shortest_path(spur_graph, spur_node, end)
        except NoRouteError:
            continue
        total = root[:-1] + spur_path
        if any(total == path for path in paths):
            continue
        if any(total == candidate for _, candidate in candidates):
            continue
        candidates.append((_path_cost(graph, total), total))
