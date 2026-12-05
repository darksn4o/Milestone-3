"""Simulation engine composed from mixins."""

from __future__ import annotations

from typing import Any

from models import Connection, SimulationStep, Zone
from pathfinding import build_graph

from .checks import ChecksMixin
from .engine import EngineMixin
from .proposals import ProposalsMixin
from .resolver import ResolverMixin
from .routing import RoutingMixin
from .runner import RunnerMixin
from .types import _Transit


class Simulation(
    RoutingMixin,
    ProposalsMixin,
    ResolverMixin,
    ChecksMixin,
    EngineMixin,
    RunnerMixin,
):
    """Turn-based drone movement simulation."""

    def __init__(
        self,
        zones: dict[str, Zone],
        connections: list[Connection],
        nb_drones: int,
        start_hub: str,
        end_hub: str,
    ) -> None:
        """Set up the map, the fleet and the route assignments.

        Args:
            zones: All zones of the map, keyed by name.
            connections: All bidirectional links of the map.
            nb_drones: Number of drones to simulate.
            start_hub: Name of the zone where drones start.
            end_hub: Name of the zone where drones are delivered.

        Raises:
            NoRouteError: If no route connects the start hub to the
                end hub (disconnected map or blocked zones).
        """
        self.zones = zones
        self.nb_drones = nb_drones
        self.start_hub = start_hub
        self.end_hub = end_hub
        self.graph = build_graph(zones, connections)
        self._index_links(connections)
        self._init_world_state(start_hub, nb_drones)
        if start_hub == end_hub:
            self.delivered = set(range(1, nb_drones + 1))
        else:
            self._assign_routes()

    def _init_world_state(self, start_hub: str, nb_drones: int) -> None:
        """Reset occupancies, positions and route tables.

        Args:
            start_hub: Name of the zone where drones start.
            nb_drones: Number of drones to simulate.
        """
        self.zone_occ: dict[str, int] = {name: 0 for name in self.zones}
        self.zone_occ[start_hub] = nb_drones
        self.conn_occ: dict[str, int] = {
            name: 0 for name in self._link_caps
        }
        self.positions: dict[int, str] = {
            drone: start_hub for drone in range(1, nb_drones + 1)
        }
        self.transit: dict[int, _Transit] = {}
        self.delivered = set()
        self.routes: dict[int, list[str]] = {}
        self.route_index: dict[int, int] = {}


def simulate_detailed(mapping: dict[str, Any]) -> list[SimulationStep]:
    """Run the simulation and return structured turn snapshots.

    Args:
        mapping: Parsed map as returned by ``parse_map``.

    Returns:
        One :class:`SimulationStep` per turn.

    Raises:
        NoRouteError: If the start hub cannot reach the end hub.
        RuntimeError: If the simulation deadlocks.
    """
    nb_drones = int(mapping["nb_drones"])
    start_hub = str(mapping["start_hub"])
    end_hub = str(mapping["end_hub"])
    zones: dict[str, Zone] = mapping["zones"]
    connections: list[Connection] = mapping["connections"]
    simulation = Simulation(
        zones, connections, nb_drones, start_hub, end_hub
    )
    return simulation.run()


def simulate(mapping: dict[str, Any]) -> list[str]:
    """Run the simulation and return the PDF output format.

    Args:
        mapping: Parsed map as returned by ``parse_map``.

    Returns:
        One string per turn; the moves of a turn joined by single
        spaces, each formatted as ``D<id>-<zone>`` or
        ``D<id>-<connection>`` for a drone in flight toward a
        restricted zone.

    Raises:
        NoRouteError: If the start hub cannot reach the end hub.
        RuntimeError: If the simulation deadlocks.
    """
    steps = simulate_detailed(mapping)
    return [" ".join(step.moves) for step in steps]
