from collections import defaultdict
from typing import Any, Iterable
from helper.models import Connection, Zone
from helper.graph import build_graph, shortest_path

def simulate(mapping: dict[str, Any]) -> list[str]:
    """Run a simple but valid turn-based simulation of drone movement."""
    nb_drones = int(mapping["nb_drones"])
    start_hub = mapping["start_hub"]
    end_hub = mapping["end_hub"]
    zones = mapping["zones"]
    connections = mapping["connections"]

    graph = build_graph(zones, connections)
    routes = {drone: shortest_path(graph, start_hub, end_hub) for drone in range(1, nb_drones + 1)}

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
