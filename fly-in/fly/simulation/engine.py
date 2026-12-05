"""Apply/attempt turn mechanics."""

from __future__ import annotations

from models import SimulationStep

from .helpers import _end_occupancy
from .base import SimulationBase
from .types import _Proposal, _Transit


class EngineMixin(SimulationBase):
    """Mixin methods for Simulation."""

    def _commit_arrivals(
        self,
        landings: dict[int, _Transit],
        moves: list[tuple[int, str]],
    ) -> None:
        """Land every drone that started a restricted crossing.

        The occupancy cost of the landing was already folded into the
        working copies and validated by :meth:`_resolve` against the
        landing turn, where the departures of that same turn free the
        space first (VII.3: a space vacated this turn is available to
        another drone during that same turn).  Each landed drone is
        added to its destination exactly once and the origin zone is
        never decremented again.

        Args:
            landings: Transit legs to land this turn, keyed by drone.
            moves: Move list of the turn, appended in place.
        """
        for drone in sorted(landings):
            leg = landings[drone]
            self.transit.pop(drone)
            self.positions[drone] = leg.destination
            if leg.destination == self.end_hub:
                self.delivered.add(drone)
            moves.append((drone, f"D{drone}-{leg.destination}"))

    def _apply_moves(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        moves: list[tuple[int, str]],
    ) -> None:
        """Commit the resolved moves to the world state.

        All accepted moves land at once: zones and connections are
        recomputed from the working copies, positions advance and
        restricted crossings enter transit.

        Args:
            kept: The conflict-free proposals for this turn.
            occ: Zone occupancy after this turn's arrivals.
            conn: Connection occupancy after this turn's arrivals.
            moves: Move list of the turn, appended in place.
        """
        self._refresh_occupancies(kept, occ, conn)
        for proposal in kept:
            self._record_move(proposal, moves)

    def _refresh_occupancies(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
    ) -> None:
        """Recompute zone and connection occupancy from the copies.

        Args:
            kept: The conflict-free proposals for this turn.
            occ: Zone occupancy after this turn's arrivals.
            conn: Connection occupancy after this turn's arrivals.
        """
        self.zone_occ = _end_occupancy(kept, occ)
        self.conn_occ = dict(conn)
        for proposal in kept:
            if proposal.restricted:
                self.conn_occ[proposal.connection] += 1

    def _record_move(
        self, proposal: _Proposal, moves: list[tuple[int, str]]
    ) -> None:
        """Advance one drone and append its move to the turn.

        Args:
            proposal: The accepted move of the drone.
            moves: Move list of the turn, appended in place.
        """
        drone = proposal.drone
        self.route_index[drone] += 1
        if proposal.restricted:
            self.positions[drone] = proposal.connection
            self.transit[drone] = _Transit(
                origin=proposal.origin,
                connection=proposal.connection,
                destination=proposal.destination,
            )
            moves.append((drone, f"D{drone}-{proposal.connection}"))
        else:
            self.positions[drone] = proposal.destination
            moves.append((drone, f"D{drone}-{proposal.destination}"))
            if proposal.destination == self.end_hub:
                self.delivered.add(drone)

    def _attempt_turn(self, turn: int) -> SimulationStep | None:
        """Try to advance the simulation by exactly one turn.

        The forced landings of the turn are folded into the working
        occupancy first, so :meth:`_resolve` can weigh them against
        the departures that free their space during the same turn.

        Args:
            turn: One-based number of the turn being run.

        Returns:
            The recorded state after the turn, or ``None`` when no
            drone could move or arrive (the world is frozen).

        Raises:
            RuntimeError: If the capacity rules cannot be satisfied
                for this turn.
        """
        landings, occ, conn = self._working_state()
        proposals = self._collect_proposals(set(landings))
        kept = self._resolve(proposals, occ, conn, landings)
        if not landings and not kept:
            return None
        moves: list[tuple[int, str]] = []
        self._commit_arrivals(landings, moves)
        self._apply_moves(kept, occ, conn, moves)
        return self._build_step(turn, moves)

    def _working_state(
        self,
    ) -> tuple[dict[int, _Transit], dict[str, int], dict[str, int]]:
        """Fold this turn's forced landings into working copies.

        The landing turn frees its space first (VII.3), so every
        landing adds an arrival to its destination zone and releases
        its connection before any proposal is weighed.

        Returns:
            The landing legs of the turn, the zone occupancy and the
            connection occupancy the resolution works on.
        """
        landings = dict(self.transit)
        occ = dict(self.zone_occ)
        conn = dict(self.conn_occ)
        for leg in landings.values():
            occ[leg.destination] += 1
            conn[leg.connection] -= 1
        return landings, occ, conn

    def _build_step(
        self, turn: int, moves: list[tuple[int, str]]
    ) -> SimulationStep:
        """Record the world state after a turn.

        Args:
            turn: One-based number of the turn being run.
            moves: Move list of the turn.

        Returns:
            The step of the simulation log for this turn.
        """
        ordered = [text for _, text in sorted(moves)]
        return SimulationStep(
            turn=turn,
            moves=ordered,
            positions=dict(self.positions),
            zone_occupancy={
                name: self.zone_occ[name] for name in self.zones
            },
            connection_occupancy=dict(self.conn_occ),
            delivered=tuple(sorted(self.delivered)),
        )
