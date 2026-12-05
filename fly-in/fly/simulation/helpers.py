"""Pure helpers for occupancy and proposal bookkeeping."""

from __future__ import annotations

from collections import Counter
from .types import _PassStats, _Proposal


def _end_occupancy(
    proposals: list[_Proposal], occ: dict[str, int]
) -> dict[str, int]:
    """Return zone occupancy once every planned departure applied.

    A space vacated by a departure is available to another drone in
    the same turn (VII.3), so departures free their zone before the
    arrivals of that turn are counted.

    Args:
        proposals: Proposals still under consideration.
        occ: Zone occupancy after this turn's forced landings.

    Returns:
        The occupancy of every zone at the end of the turn.
    """
    zone_out: Counter[str] = Counter(
        proposal.origin for proposal in proposals
    )
    zone_in: Counter[str] = Counter(
        proposal.destination
        for proposal in proposals
        if not proposal.restricted
    )
    return {
        name: occ[name] - zone_out[name] + zone_in[name]
        for name in occ
    }


def _landing_turn_occupancy(
    proposals: list[_Proposal], occ: dict[str, int]
) -> dict[str, int]:
    """Return zone occupancy of the turn after this one.

    On top of this turn's end state, every crossing committed now
    lands on its restricted destination next turn (VII.3), so each
    restricted proposal adds one arrival to its destination.

    Args:
        proposals: Proposals committed for the current turn.
        occ: Zone occupancy after this turn's forced landings.

    Returns:
        The occupancy the landing turn starts from.
    """
    occ_next = _end_occupancy(proposals, occ)
    for proposal in proposals:
        if proposal.restricted:
            occ_next[proposal.destination] += 1
    return occ_next


def _pass_stats(
    proposals: list[_Proposal], occ: dict[str, int]
) -> _PassStats:
    """Tally one conflict-resolution pass over the kept proposals.

    Args:
        proposals: Proposals still under consideration.
        occ: Zone occupancy after this turn's forced landings.

    Returns:
        The departures, connection starts, queued landings and
        end-of-turn occupancy every conflict check reads.
    """
    return _PassStats(
        zone_out=Counter(proposal.origin for proposal in proposals),
        conn_on=Counter(proposal.connection for proposal in proposals),
        pending=Counter(
            proposal.destination
            for proposal in proposals
            if proposal.restricted
        ),
        end_occ=_end_occupancy(proposals, occ),
    )


def _split_kept_moves(
    kept: list[_Proposal],
) -> tuple[set[int], dict[int, str]]:
    """Split the committed moves into crossings and settled moves.

    Args:
        kept: Proposals committed for the current turn.

    Returns:
        The drones still crossing toward a restricted zone and the
        destinations of the drones that moved to a normal zone.
    """
    crossing: set[int] = set()
    moved: dict[int, str] = {}
    for proposal in kept:
        if proposal.restricted:
            crossing.add(proposal.drone)
        else:
            moved[proposal.drone] = proposal.destination
    return crossing, moved
