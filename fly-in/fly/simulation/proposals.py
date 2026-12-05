"""Movement proposal helpers."""

from __future__ import annotations

from .helpers import _landing_turn_occupancy, _split_kept_moves
from .base import SimulationBase
from .types import _Proposal, _Transit, _connection_name


class ProposalsMixin(SimulationBase):
    """Mixin methods for Simulation."""

    def _make_proposal(
        self, drone: int, origin: str, destination: str
    ) -> _Proposal:
        """Describe the next hop a drone proposes for this turn.

        Args:
            drone: Drone identifier.
            origin: Zone the drone leaves.
            destination: Zone the drone enters.

        Returns:
            The proposal, marked restricted when the destination is
            a restricted zone.
        """
        connection = self._link(origin, destination)
        return _Proposal(
            drone=drone,
            origin=origin,
            destination=destination,
            connection=_connection_name(connection),
            restricted=(
                self.zones[destination].zone_type == "restricted"
            ),
        )

    def _collect_proposals(
        self, arrived: set[int]
    ) -> list[_Proposal]:
        """Propose one route move per settled drone.

        Proposals are only suggestions computed from the start-of-turn
        state; conflicts are resolved afterwards, so no drone decides
        from a half-updated world.

        Args:
            arrived: Drones that landed this turn and cannot move
                again until the next turn.

        Returns:
            One proposal per eligible drone, ordered by drone id.
        """
        proposals: list[_Proposal] = []
        for drone in range(1, self.nb_drones + 1):
            if drone in self.delivered or drone in arrived:
                continue
            next_zone = self._next_hop(drone)
            if next_zone is None:
                continue
            origin = self.positions[drone]
            proposals.append(
                self._make_proposal(drone, origin, next_zone)
            )
        return proposals

    def _future_origin(
        self,
        drone: int,
        moved: dict[int, str],
        landings: dict[int, _Transit],
    ) -> tuple[str, int]:
        """Return where a drone starts the next turn and its index.

        A drone that moved to a normal zone stands on that zone with
        its route advanced; one that lands from a crossing stands on
        its destination with the route index untouched; every other
        drone has not moved at all.

        Args:
            drone: Drone identifier.
            moved: Destinations of the settled moves of this turn.
            landings: Transit legs landing during the current turn.

        Returns:
            The zone the drone occupies next turn and the index of
            its route node there.
        """
        destination = moved.get(drone)
        if destination is not None:
            return destination, self.route_index[drone] + 1
        if drone in landings:
            return landings[drone].destination, self.route_index[drone]
        return self.positions[drone], self.route_index[drone]

    def _future_proposals(
        self,
        kept: list[_Proposal],
        landings: dict[int, _Transit],
    ) -> list[_Proposal]:
        """Propose the moves of the turn after this one.

        The landing turn is simulated from the state the current
        turn would leave behind: a drone that started a restricted
        crossing is still in flight, lands at the start of the next
        turn and cannot move again on that turn, while every other
        drone is settled on its route and proposes its next hop.

        Args:
            kept: Proposals committed for the current turn.
            landings: Transit legs landing during the current turn.

        Returns:
            One proposal per settled, undelivered drone that still
            has a next hop on its route.
        """
        crossing, moved = _split_kept_moves(kept)
        proposals: list[_Proposal] = []
        for drone in range(1, self.nb_drones + 1):
            if drone in self.delivered or drone in crossing:
                continue
            origin, index = self._future_origin(drone, moved, landings)
            route = self.routes[drone]
            if index + 1 >= len(route):
                continue
            next_zone = route[index + 1]
            proposals.append(
                self._make_proposal(drone, origin, next_zone)
            )
        return proposals

    def _landing_turn_ok(
        self, kept: list[_Proposal], occ: dict[str, int],
        landings: dict[int, _Transit],
    ) -> bool:
        """Tell whether the landing turn can be scheduled.

        A restricted crossing committed this turn forces its
        landing on the next turn, so that turn is simulated from
        the state this one would leave behind: when its capacity
        rules cannot be satisfied, the crossing must be cancelled
        now instead of deadlocking on the landing turn.

        Args:
            kept: Proposals committed for the current turn.
            occ: Zone occupancy after this turn's forced landings.
            landings: Transit legs landing during the current turn.

        Returns:
            ``True`` when no crossing is committed or the next
            turn resolves without a capacity conflict.
        """
        if not any(proposal.restricted for proposal in kept):
            return True
        occ_next = _landing_turn_occupancy(kept, occ)
        conn_next: dict[str, int] = {name: 0 for name in self._link_caps}
        proposals = self._future_proposals(kept, landings)
        try:
            # landings=None: the simulated turn does not simulate
            # its own landing turn (a single step of look-ahead).
            self._resolve(proposals, occ_next, conn_next, None)
        except RuntimeError:
            return False
        return True
