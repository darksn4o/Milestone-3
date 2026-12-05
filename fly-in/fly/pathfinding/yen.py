"""Yen k-shortest paths."""

from models import NoRouteError

from .dijkstra import shortest_path
from .graph import _subgraph
from .weights import _edge_weight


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
