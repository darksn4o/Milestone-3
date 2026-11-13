from helper.models import Connection, Zone

from typing import Any, Iterable
from collections import defaultdict, deque


def _zone_weight(zone_type: str) -> int:
    weights = {"normal": 1, "priority": 1, "restricted": 2, "blocked": 10_000}
    return weights.get(zone_type, 1)


def build_graph(zones: dict[str, Zone], connections: Iterable[Connection]) -> dict[str, list[tuple[str, int]]]:
    graph: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for zone in zones.values():
        graph[zone.name] = []
    for connection in connections:
        a = connection.a
        b = connection.b
        cost_a = _zone_weight(zones[b].zone_type)
        cost_b = _zone_weight(zones[a].zone_type)
        graph[a].append((b, cost_a))
        graph[b].append((a, cost_b))
    return graph


def shortest_path(graph: dict[str, list[tuple[str, int]]], start: str, end: str) -> list[str]:
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    best_cost: dict[str, int] = {start: 0}
    prev: dict[str, str | None] = {start: None}

    while queue:
        node, cost = queue.popleft()
        if node == end:
            break
        for nxt, edge_cost in graph.get(node, []):
            new_cost = cost + edge_cost
            if new_cost < best_cost.get(nxt, float("inf")):
                best_cost[nxt] = new_cost
                prev[nxt] = node
                queue.append((nxt, new_cost))

    if end not in prev:
        raise ValueError(f"No valid route from {start!r} to {end!r}")

    path: list[str] = []
    current: str | None = end
    while current is not None:
        path.append(current)
        current = prev[current]
    path.reverse()
    return path
