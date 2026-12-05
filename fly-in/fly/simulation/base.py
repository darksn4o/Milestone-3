"""Typed base for the simulation mixins."""

from __future__ import annotations

from collections import Counter

from models import Connection, SimulationStep, Zone

from .types import _PassStats, _Proposal, _Transit


class SimulationBase:
    """Shared state and method interface for simulation mixins."""

    zones: dict[str, Zone]
    nb_drones: int
    start_hub: str
    end_hub: str
    graph: dict[str, list[tuple[str, int]]]
    _link_caps: dict[str, int]
    _pair_to_conn: dict[tuple[str, str], Connection]
    zone_occ: dict[str, int]
    conn_occ: dict[str, int]
    positions: dict[int, str]
    transit: dict[int, _Transit]
    delivered: set[int]
    routes: dict[int, list[str]]
    route_index: dict[int, int]

    @staticmethod
    def _pair(a: str, b: str) -> tuple[str, str]:
        return (a, b) if a <= b else (b, a)

    def _index_links(self, connections: list[Connection]) -> None:
        raise NotImplementedError

    def _assign_routes(self) -> None:
        raise NotImplementedError

    def _capacity(self, zone_name: str) -> int:
        raise NotImplementedError

    def _link(self, origin: str, destination: str) -> Connection:
        raise NotImplementedError

    def _next_hop(self, drone: int) -> str | None:
        raise NotImplementedError

    def _reroute_all(self) -> None:
        raise NotImplementedError

    def _make_proposal(
        self, drone: int, origin: str, destination: str
    ) -> _Proposal:
        raise NotImplementedError

    def _collect_proposals(self, arrived: set[int]) -> list[_Proposal]:
        raise NotImplementedError

    def _future_origin(
        self,
        drone: int,
        moved: dict[int, str],
        landings: dict[int, _Transit],
    ) -> tuple[str, int]:
        raise NotImplementedError

    def _future_proposals(
        self,
        kept: list[_Proposal],
        landings: dict[int, _Transit],
    ) -> list[_Proposal]:
        raise NotImplementedError

    def _landing_turn_ok(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        landings: dict[int, _Transit],
    ) -> bool:
        raise NotImplementedError

    def _resolve(
        self,
        proposals: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        landings: dict[int, _Transit] | None,
    ) -> list[_Proposal]:
        raise NotImplementedError

    def _releasable(
        self,
        proposal: _Proposal,
        occ: dict[str, int],
        zone_out: Counter[str],
    ) -> bool:
        raise NotImplementedError

    def _pick_overflow_victim(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        raise NotImplementedError

    def _victim_queued(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        raise NotImplementedError

    def _victim_link(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        raise NotImplementedError

    def _victim_zone(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        stats: _PassStats,
    ) -> _Proposal | None:
        raise NotImplementedError

    def _victim_arrival(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        stats: _PassStats,
        name: str,
    ) -> _Proposal | None:
        raise NotImplementedError

    def _reject_impossible(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        stats: _PassStats,
    ) -> None:
        raise NotImplementedError

    def _reject_pending(
        self, kept: list[_Proposal], stats: _PassStats
    ) -> None:
        raise NotImplementedError

    def _reject_link(
        self, conn: dict[str, int], stats: _PassStats
    ) -> None:
        raise NotImplementedError

    def _reject_zone(
        self, occ: dict[str, int], stats: _PassStats
    ) -> None:
        raise NotImplementedError

    def _landing_victim(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        landings: dict[int, _Transit],
        stats: _PassStats,
    ) -> _Proposal | None:
        raise NotImplementedError

    def _commit_arrivals(
        self,
        landings: dict[int, _Transit],
        moves: list[tuple[int, str]],
    ) -> None:
        raise NotImplementedError

    def _apply_moves(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
        moves: list[tuple[int, str]],
    ) -> None:
        raise NotImplementedError

    def _refresh_occupancies(
        self,
        kept: list[_Proposal],
        occ: dict[str, int],
        conn: dict[str, int],
    ) -> None:
        raise NotImplementedError

    def _record_move(
        self, proposal: _Proposal, moves: list[tuple[int, str]]
    ) -> None:
        raise NotImplementedError

    def _attempt_turn(self, turn: int) -> SimulationStep | None:
        raise NotImplementedError

    def _working_state(
        self,
    ) -> tuple[dict[int, _Transit], dict[str, int], dict[str, int]]:
        raise NotImplementedError

    def _build_step(
        self, turn: int, moves: list[tuple[int, str]]
    ) -> SimulationStep:
        raise NotImplementedError

    def _run_turn(self, turn: int) -> SimulationStep:
        raise NotImplementedError

    def _rerun_after_reroute(
        self, turn: int, failure: str | None
    ) -> SimulationStep:
        raise NotImplementedError

    def run(self) -> list[SimulationStep]:
        raise NotImplementedError
