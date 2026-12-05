"""Dijkstra shortest path."""

import heapq

from models import NoRouteError

from .weights import _INFINITY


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
