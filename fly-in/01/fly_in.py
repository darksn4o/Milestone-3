from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


VALID_ZONE_TYPES = {"normal", "restricted", "priority", "blocked"}


@dataclass(frozen=True)
class Zone:
    name: str
    x: int
    y: int
    zone_type: str = "normal"
    max_drones: int = 1
    is_start: bool = False
    is_end: bool = False


@dataclass(frozen=True)
class Connection:
    a: str
    b: str
    max_link_capacity: int = 1


def _parse_metadata(raw_metadata: str | None, *, is_zone: bool) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    if not raw_metadata:
        return metadata
    for item in raw_metadata.strip().strip("[]").split():
        if "=" not in item:
            raise ValueError(f"Invalid metadata item: {item!r}")
        key, value = item.split("=", 1)
        metadata[key] = value
    if is_zone:
        zone_type = metadata.get("zone", "normal")
        if zone_type not in VALID_ZONE_TYPES:
            raise ValueError(f"Invalid zone type: {zone_type!r}")
        metadata["zone"] = zone_type
        metadata["max_drones"] = int(metadata.get("max_drones", 1))
        if metadata["max_drones"] <= 0:
            raise ValueError(f"Zone max_drones must be positive: {metadata['max_drones']}")
    else:
        capacity = int(metadata.get("max_link_capacity", 1))
        if capacity <= 0:
            raise ValueError(f"Connection max_link_capacity must be positive: {capacity}")
        metadata["max_link_capacity"] = capacity
    return metadata


def parse_map(path: str | Path) -> dict[str, Any]:
    """Parse a Fly-in map file and validate its structure."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Map file not found: {file_path}")

    nb_drones: int | None = None
    start_hub: str | None = None
    end_hub: str | None = None
    zones: dict[str, Zone] = {}
    connections: list[Connection] = []
    seen_connections: set[tuple[str, str]] = set()

    for line_number, raw_line in enumerate(file_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("nb_drones:"):
            value = line.split(":", 1)[1].strip()
            try:
                nb_drones = int(value)
            except ValueError as exc:
                raise ValueError(f"Line {line_number}: invalid nb_drones value: {value!r}") from exc
            if nb_drones <= 0:
                raise ValueError(f"Line {line_number}: nb_drones must be positive")
            continue

        if line.startswith("start_hub:"):
            start_hub = line.split(":", 1)[1].strip()
            continue

        if line.startswith("end_hub:"):
            end_hub = line.split(":", 1)[1].strip()
            continue

        if line.startswith("zone:"):
            body = line.split(":", 1)[1].strip()
            parts = body.split()
            if len(parts) < 3:
                raise ValueError(f"Line {line_number}: invalid zone declaration")
            name, x_text, y_text = parts[:3]
            metadata = None
            if len(parts) > 3:
                metadata = " ".join(parts[3:])
            try:
                x_coord = int(x_text)
                y_coord = int(y_text)
            except ValueError as exc:
                raise ValueError(f"Line {line_number}: coordinates must be integers") from exc
            meta = _parse_metadata(metadata, is_zone=True)
            zone_type = meta.get("zone", "normal")
            max_drones = meta.get("max_drones", 1)
            if name in zones:
                raise ValueError(f"Line {line_number}: duplicate zone name: {name}")
            zone = Zone(
                name=name,
                x=x_coord,
                y=y_coord,
                zone_type=zone_type,
                max_drones=max_drones,
                is_start=name == start_hub,
                is_end=name == end_hub,
            )
            zones[name] = zone
            continue

        if line.startswith("connection:"):
            body = line.split(":", 1)[1].strip()
            match = body.split()
            if len(match) == 0:
                raise ValueError(f"Line {line_number}: empty connection declaration")
            connection_part = match[0]
            metadata = " ".join(match[1:]) if len(match) > 1 else None
            if "-" not in connection_part:
                raise ValueError(f"Line {line_number}: invalid connection declaration: {connection_part!r}")
            a_name, b_name = connection_part.split("-", 1)
            if a_name == b_name:
                raise ValueError(f"Line {line_number}: connection cannot link a zone to itself")
            if a_name not in zones or b_name not in zones:
                raise ValueError(f"Line {line_number}: connection references undefined zones: {a_name}-{b_name}")
            key = tuple(sorted((a_name, b_name)))
            if key in seen_connections:
                raise ValueError(f"Line {line_number}: duplicate connection: {a_name}-{b_name}")
            seen_connections.add(key)
            meta = _parse_metadata(metadata, is_zone=False)
            connections.append(
                Connection(a=a_name, b=b_name, max_link_capacity=meta.get("max_link_capacity", 1))
            )
            continue

        raise ValueError(f"Line {line_number}: invalid syntax: {raw_line!r}")

    if nb_drones is None:
        raise ValueError("Missing nb_drones declaration")
    if start_hub is None or end_hub is None:
        raise ValueError("A map must define exactly one start_hub and one end_hub")
    if start_hub not in zones or end_hub not in zones:
        raise ValueError("start_hub and end_hub must match declared zones")

    return {
        "nb_drones": nb_drones,
        "start_hub": start_hub,
        "end_hub": end_hub,
        "zones": zones,
        "connections": connections,
    }


def _zone_weight(zone_type: str) -> int:
    weights = {"normal": 1, "priority": 1, "restricted": 2, "blocked": 10_000}
    return weights.get(zone_type, 1)


def _build_graph(zones: dict[str, Zone], connections: Iterable[Connection]) -> dict[str, list[tuple[str, int]]]:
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


def _shortest_path(graph: dict[str, list[tuple[str, int]]], start: str, end: str) -> list[str]:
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


def simulate(mapping: dict[str, Any]) -> list[str]:
    """Run a simple but valid turn-based simulation of drone movement."""
    nb_drones = int(mapping["nb_drones"])
    start_hub = mapping["start_hub"]
    end_hub = mapping["end_hub"]
    zones = mapping["zones"]
    connections = mapping["connections"]

    graph = _build_graph(zones, connections)
    routes = {drone: _shortest_path(graph, start_hub, end_hub) for drone in range(1, nb_drones + 1)}

    occupied: dict[str, int] = defaultdict(int)
    occupied[start_hub] = nb_drones
    current_positions = {drone: start_hub for drone in range(1, nb_drones + 1)}
    delivered: set[int] = set()
    transit: dict[int, tuple[str, str, str, int]] = {}
    steps: list[str] = []

    while len(delivered) < nb_drones:
        move_log: list[str] = []

        for drone in range(1, nb_drones + 1):
            if drone in delivered:
                continue

            if drone in transit:
                prev_zone, connection_name, destination, remaining = transit[drone]
                if remaining <= 1:
                    occupied[prev_zone] = max(0, occupied.get(prev_zone, 0) - 1)
                    occupied[destination] = occupied.get(destination, 0) + 1
                    current_positions[drone] = destination
                    move_log.append(f"D{drone}-{destination}")
                    if destination == end_hub:
                        delivered.add(drone)
                    del transit[drone]
                else:
                    transit[drone] = (prev_zone, connection_name, destination, remaining - 1)
                    move_log.append(f"D{drone}-{connection_name}")
                continue

            current = current_positions[drone]
            if current == end_hub:
                delivered.add(drone)
                continue

            path = routes[drone]
            index = path.index(current)
            if index + 1 >= len(path):
                delivered.add(drone)
                continue

            destination = path[index + 1]
            zone_cap = zones[destination].max_drones if destination in zones else 1

            if destination == end_hub:
                if occupied.get(current, 0) > 0:
                    occupied[current] = max(0, occupied.get(current, 0) - 1)
                occupied[destination] = occupied.get(destination, 0) + 1
                current_positions[drone] = destination
                move_log.append(f"D{drone}-{destination}")
                delivered.add(drone)
                continue

            if zones[destination].zone_type == "restricted":
                connection_name = f"{current}-{destination}"
                if occupied.get(destination, 0) < zone_cap:
                    occupied[current] = max(0, occupied.get(current, 0) - 1)
                    transit[drone] = (current, connection_name, destination, 1)
                    move_log.append(f"D{drone}-{connection_name}")
                    current_positions[drone] = destination
                continue

            if occupied.get(destination, 0) < zone_cap:
                occupied[current] = max(0, occupied.get(current, 0) - 1)
                occupied[destination] = occupied.get(destination, 0) + 1
                current_positions[drone] = destination
                move_log.append(f"D{drone}-{destination}")

        if move_log:
            steps.append(" ".join(move_log))
        else:
            raise RuntimeError("Simulation deadlocked before all drones reached the end zone")

    return steps


def main() -> None:
    """Tiny CLI for parsing and running a sample map."""
    map_file = Path(__file__).with_name("maps").joinpath("complex.map")
    data = parse_map(map_file)
    steps = simulate(data)
    print("Simulation steps:")
    for step in steps:
        print(step)


if __name__ == "__main__":
    main()
