"""Conflict resolution helpers."""

from __future__ import annotations

from collections import Counter

from .helpers import _pass_stats
from .base import SimulationBase
from .types import _PassStats, _Proposal, _Transit


class ResolverMixin(SimulationBase):
    """Mixin methods for Simulation."""

    def _resolve(
        self, proposals: list[_Proposal], occ: dict[str, int],
        conn: dict[str, int], landings: dict[int, _Transit] | None,
    ) -> list[_Proposal]:
        """Drop proposals that would violate a capacity rule.

        The highest drone id is cancelled first so low ids keep
        priority: a proposal breaking a rule is dropped and the
        rest re-checked until nothing conflicts; cancelling only
        frees resources, so the loop terminates.

        Args:
            proposals: All proposed moves, ordered by drone id.
            occ: Zone occupancy after this turn's forced landings.
            conn: Connection occupancy after this turn's landings.
            landings: Transit legs landing this turn, or ``None``.

        Returns:
            The proposals that may be committed this turn.

        Raises:
            RuntimeError: If a capacity rule cannot be satisfied by
                cancelling any subset of the proposals.
        """
        kept = list(proposals)
        while True:
            stats = _pass_stats(kept, occ)
            victim = self._pick_overflow_victim(kept, occ, conn, stats)
            if victim is None:
                self._reject_impossible(kept, occ, conn, stats)
                if landings is not None:
                    victim = self._landing_victim(kept, occ, landings, stats)
            if victim is None:
                return kept
            kept.remove(victim)

    def _releasable(
        self,
        proposal: _Proposal,
        occ: dict[str, int],
        zone_out: Counter[str],
    ) -> bool:
        """Tell whether a proposal may be cancelled.

        A proposal is never cancelled when its origin zone would then
        overflow even with no drone moving in: those departures are
        exactly what frees the space a forced landing needs.

        Args:
            proposal: Candidate victim.
            occ: Zone occupancy after this turn's forced landings.
            zone_out: Departures planned for this turn.

        Returns:
            ``True`` unless the origin zone would still exceed its
            capacity after the cancellation even if no drone moved
            into it this turn.
        """
        origin = proposal.origin
        return (
            occ[origin] - zone_out[origin] + 1
            <= self._capacity(origin)
        )

    def _pick_overflow_victim(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        """Pick the highest-id proposal breaking a capacity rule.

        The three passes run in priority order: a restricted
        destination with too many queued landings, then a move over
        ``max_link_capacity``, then a zone over ``max_drones`` at the
        end of the turn.  A proposal whose origin would then overflow
        is never chosen (see :meth:`_releasable`).

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            conn: Connection occupancy after this turn's landings.
            stats: Tallies of the current pass.

        Returns:
            The proposal to cancel, or ``None`` when the kept set is
            conflict-free.
        """
        victim = self._victim_queued(kept, occ, stats)
        if victim is None:
            victim = self._victim_link(kept, occ, conn, stats)
        if victim is None:
            victim = self._victim_zone(kept, occ, stats)
        return victim

    def _victim_queued(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        """Pick the crossing whose destination cannot queue it.

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            stats: Tallies of the current pass.

        Returns:
            The highest-id proposal to cancel, or ``None`` when no
            queued landing exceeds its zone capacity.
        """
        for proposal in reversed(kept):
            if not proposal.restricted:
                continue
            dest = proposal.destination
            if stats.pending[dest] <= self._capacity(dest):
                continue
            if self._releasable(proposal, occ, stats.zone_out):
                return proposal
        return None

    def _victim_link(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        """Pick the move that would start over ``max_link_capacity``.

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            conn: Connection occupancy after this turn's landings.
            stats: Tallies of the current pass.

        Returns:
            The highest-id proposal to cancel, or ``None`` when every
            connection stays within its capacity.
        """
        for proposal in reversed(kept):
            name = proposal.connection
            if conn[name] + stats.conn_on[name] > self._link_caps[name]:
                if self._releasable(proposal, occ, stats.zone_out):
                    return proposal
        return None

    def _victim_zone(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        """Pick the arrival that would end a zone over capacity.

        Only a move landing this turn raises ``end_occ``: a
        restricted crossing lands on the *next* turn, so it is
        bounded by :meth:`_victim_queued` while it queues and can
        never be the arrival that fills a zone now.  Picking the
        normal arrivals therefore always shrinks the overflow by
        one per cancellation, and cancelling one is always legal:
        its drone simply waits in its origin one more turn.

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            stats: Tallies of the current pass.

        Returns:
            The highest-id proposal to cancel, or ``None`` when every
            zone stays within its capacity.
        """
        for name in occ:
            if stats.end_occ[name] <= self._capacity(name):
                continue
            victim = self._victim_arrival(kept, occ, stats, name)
            if victim is not None:
                return victim
        return None

    def _victim_arrival(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        stats: _PassStats,
        name: str,
    ) -> _Proposal | None:
        """Pick the move that fills zone ``name`` past its capacity.

        Args:
            kept: Proposals still under consideration.
            occ: Zone occupancy after this turn's forced landings.
            stats: Tallies of the current pass.
            name: Zone whose end-of-turn occupancy overflows.

        Returns:
            The highest-id arrival to cancel, or ``None`` when no
            arrival into ``name`` may be released.
        """
        for proposal in reversed(kept):
            if proposal.restricted:
                continue
            if proposal.destination != name:
                continue
            if self._releasable(proposal, occ, stats.zone_out):
                return proposal
        return None
