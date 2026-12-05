"""Hard capacity checks and landing victim selection."""

from __future__ import annotations

from .base import SimulationBase
from .types import _PassStats, _Proposal, _Transit


class ChecksMixin(SimulationBase):
    """Mixin methods for Simulation."""

    def _reject_impossible(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        stats: _PassStats,
    ) -> None:
        """Raise when no subset of the kept proposals satisfies a rule.

        Constraints checked, in order:

        1. a restricted destination must have room for every arrival
           planned for the next turn; the drones already in the zone
           vacate it on the landing turn (VII.3), so only the
           landings themselves are bounded by ``max_drones``;
        2. a connection must stay within ``max_link_capacity``;
        3. every zone, including one receiving a forced landing this
           turn, must end the turn within ``max_drones`` once all
           departures are applied.

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            conn: Connection occupancy after this turn's landings.
            stats: Tallies of the current pass.

        Raises:
            RuntimeError: If a capacity rule cannot be satisfied by
                cancelling any subset of the proposals, meaning a
                landing turn cannot free enough space.
        """
        self._reject_pending(kept, stats)
        self._reject_link(conn, stats)
        self._reject_zone(occ, stats)

    def _reject_pending(
        self, kept: list[_Proposal], stats: _PassStats
    ) -> None:
        """Raise when a restricted zone cannot queue a landing.

        Args:
            kept: Proposals still under consideration.
            stats: Tallies of the current pass.

        Raises:
            RuntimeError: If a restricted destination is already at
                the capacity reserved for its landing turn.
        """
        for proposal in kept:
            dest = proposal.destination
            if stats.pending[dest] > self._capacity(dest):
                raise RuntimeError(
                    f"Zone {dest} cannot queue another crossing "
                    f"(capacity {self._capacity(dest)})"
                )

    def _reject_link(
        self, conn: dict[str, int], stats: _PassStats
    ) -> None:
        """Raise when a move would start over the link capacity.

        Args:
            conn: Connection occupancy after this turn's landings.
            stats: Tallies of the current pass.

        Raises:
            RuntimeError: If a connection has no room left for
                another move.
        """
        for name in conn:
            if conn[name] + stats.conn_on[name] > self._link_caps[name]:
                raise RuntimeError(
                    f"Connection {name} cannot start another move "
                    f"(max_link_capacity {self._link_caps[name]})"
                )

    def _reject_zone(
        self, occ: dict[str, int], stats: _PassStats
    ) -> None:
        """Raise when a zone would end the turn over capacity.

        Args:
            occ: Zone occupancy after this turn's forced landings.
            stats: Tallies of the current pass.

        Raises:
            RuntimeError: If a zone cannot free enough space for a
                landing drone.
        """
        for name in occ:
            if stats.end_occ[name] > self._capacity(name):
                raise RuntimeError(
                    f"Zone {name} cannot free enough space for a "
                    f"landing drone (capacity {self._capacity(name)})"
                )

    def _landing_victim(
        self, kept: list[_Proposal], occ: dict[str, int],
        landings: dict[int, _Transit], stats: _PassStats,
    ) -> _Proposal | None:
        """Pick the crossing to cancel when the landing turn fails.

        Prefer one whose removal alone fixes the look-ahead; when
        several crossings are guilty, cancel the last one anyway so
        the next pass can find a working subset.

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            landings: Transit legs landing during the current turn.
            stats: Tallies of the current pass.

        Returns:
            The proposal to cancel, or ``None`` when no restricted
            crossing can be released.
        """
        if self._landing_turn_ok(kept, occ, landings):
            return None
        for proposal in reversed(kept):
            if not proposal.restricted:
                continue
            if not self._releasable(proposal, occ, stats.zone_out):
                continue
            trial = [c for c in kept if c is not proposal]
            if self._landing_turn_ok(trial, occ, landings):
                return proposal
        for proposal in reversed(kept):
            if proposal.restricted:
                if self._releasable(proposal, occ, stats.zone_out):
                    return proposal
        return None
