"""Routing and route selection helpers."""

from __future__ import annotations

from models import Connection
from pathfinding import k_shortest_paths

from .base import SimulationBase
from .types import _ROUTE_CANDIDATES, _UNLIMITED_CAPACITY, _connection_name


class RoutingMixin(SimulationBase):
    """Mixin methods for Simulation."""

    @staticmethod
    def _pair(a: str, b: str) -> tuple[str, str]:
        """Return an order-independent key for a zone pair.

        Args:
            a: First zone name.
            b: Second zone name.

        Returns:
            The alphabetically sorted pair.
        """
        if a <= b:
            return (a, b)
        return (b, a)

    def _index_links(self, connections: list[Connection]) -> None:
        """Index the map's connections by zone pair and by name.

        Args:
            connections: All bidirectional links of the map.
        """
        self._links: dict[tuple[str, str], Connection] = {}
        for connection in connections:
            key = self._pair(connection.a, connection.b)
            self._links[key] = connection
        self._link_caps: dict[str, int] = {
            _connection_name(connection): connection.max_link_capacity
            for connection in connections
        }

    def _assign_routes(self) -> None:
        """Give every drone one of several candidate routes.

        Drones are spread round-robin over the cheapest distinct
        paths so the fleet is distributed across the network instead
        of funneling through a single path.
        """
        candidates = k_shortest_paths(
            self.graph, self.start_hub, self.end_hub, _ROUTE_CANDIDATES
        )
        for drone in range(1, self.nb_drones + 1):
            route = candidates[(drone - 1) % len(candidates)]
            self.routes[drone] = route
            self.route_index[drone] = 0

    def _capacity(self, zone_name: str) -> int:
        """Return the occupancy limit of a zone.

        Args:
            zone_name: Zone to inspect.

        Returns:
            ``max_drones``, or a very large number for the start and
            end hubs, whose capacity the PDF says is ignored.
        """
        if zone_name in (self.start_hub, self.end_hub):
            return _UNLIMITED_CAPACITY
        return self.zones[zone_name].max_drones

    def _link(self, origin: str, destination: str) -> Connection:
        """Return the connection between two adjacent zones.

        Args:
            origin: Zone the drone leaves.
            destination: Zone the drone enters.

        Returns:
            The connection object joining them.

        Raises:
            RuntimeError: If no connection joins the two zones, which
                means a route was not built from this map.
        """
        key = self._pair(origin, destination)
        connection = self._links.get(key)
        if connection is None:
            raise RuntimeError(
                f"Missing connection {origin}-{destination}"
            )
        return connection

    def _next_hop(self, drone: int) -> str | None:
        """Return the zone the drone should enter next.

        Args:
            drone: Drone identifier.

        Returns:
            The next zone on the drone's route, or ``None`` when the
            route is exhausted.
        """
        route = self.routes[drone]
        index = self.route_index[drone] + 1
        if index >= len(route):
            return None
        return route[index]

    def _reroute_all(self) -> None:
        """Re-plan a route for every waiting drone.

        Called when a turn produced no movement or could not satisfy
        a capacity rule: fixed routes can deadlock (for example two
        drones meeting head-on on a capacity-1 connection), so each
        waiting drone gets a fresh route from its current zone to
        the end hub.  Drones sharing one zone are handed different
        candidate paths in turn, so a queue splits over several
        exits instead of every retry failing on the same one.
        """
        waiting: dict[str, list[int]] = {}
        for drone in range(1, self.nb_drones + 1):
            if drone in self.delivered or drone in self.transit:
                continue
            waiting.setdefault(self.positions[drone], []).append(drone)
        for origin, drones in waiting.items():
            candidates = k_shortest_paths(
                self.graph, origin, self.end_hub, _ROUTE_CANDIDATES
            )
            for index, drone in enumerate(drones):
                route = candidates[index % len(candidates)]
                self.routes[drone] = route
                self.route_index[drone] = 0
