"Edge weight helpers."""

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
