"""Turn-based simulation engine for the Fly-in drone routing project.

Movement rules implemented here follow flyin.pdf sections VII.2 to
VII.5:

* every move of a turn is decided from the state at the start of the
  turn and then applied simultaneously;
* a space vacated in a turn is available to another drone in that
  same turn (VII.3): a restricted landing shares its turn with the
  departure that frees the zone;
* zone occupancy never exceeds ``max_drones`` (start and end hubs are
  unlimited);
* connection occupancy never exceeds ``max_link_capacity``;
* moving to a restricted zone takes exactly two turns: the drone
  occupies the connection on the departure turn and must arrive on the
  very next turn.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Any

from helper.graph import build_graph, k_shortest_paths
from helper.models import Connection, SimulationStep, Zone

_UNLIMITED_CAPACITY = 1 << 60
_ROUTE_CANDIDATES = 5


@dataclass(frozen=True)
class _Transit:
    """A drone crossing a connection toward a restricted zone."""

    origin: str
    connection: str
    destination: str


@dataclass(frozen=True)
class _Proposal:
    """A move proposed by one drone for the current turn."""

    drone: int
    origin: str
    destination: str
    connection: str
    restricted: bool


@dataclass(frozen=True)
class _PassStats:
    """Zone and connection tallies of one resolution pass."""

    zone_out: Counter[str]
    conn_on: Counter[str]
    pending: Counter[str]
    end_occ: dict[str, int]


def _connection_name(connection: Connection) -> str:
    """Return the declared name of a connection.

    Args:
        connection: The connection as parsed from the map.

    Returns:
        The ``name1-name2`` string used in movement output.
    """
    return f"{connection.a}-{connection.b}"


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


class Simulation:
    """Stateful turn-by-turn simulation of a drone fleet.

    The instance holds the whole world state (occupancies, transit,
    positions, delivered set) and advances it one turn at a time via
    :meth:`run`.
    """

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

    def _run_turn(self, turn: int) -> SimulationStep:
        """Advance the simulation by one turn, recovering from stalls.

        A frozen world and a capacity conflict are both retried once
        after every waiting drone has been re-routed.

        Args:
            turn: One-based number of the turn being run.

        Returns:
            The recorded state after the turn.

        Raises:
            RuntimeError: If no drone can move even after every
                waiting drone has been re-routed, or the capacity
                rules still cannot be satisfied, which freezes the
                world and can never complete the simulation.
        """
        failure: str | None = None
        try:
            step = self._attempt_turn(turn)
        except RuntimeError as exc:
            failure = str(exc)
            step = None
        if step is None:
            step = self._rerun_after_reroute(turn, failure)
        return step

    def _rerun_after_reroute(
        self, turn: int, failure: str | None
    ) -> SimulationStep:
        """Retry a turn once every waiting drone has a fresh route.

        Args:
            turn: One-based number of the turn being run.
            failure: Message of the first attempt's capacity error,
                or ``None`` when the first attempt found no move.

        Returns:
            The recorded state after the retried turn.

        Raises:
            RuntimeError: If the retried turn is still frozen or
                still fails a capacity rule, which freezes the world
                and can never complete the simulation.
        """
        self._reroute_all()
        try:
            step = self._attempt_turn(turn)
        except RuntimeError as exc:
            raise RuntimeError(
                f"Simulation stuck on turn {turn}: {exc}"
            ) from exc
        if step is None:
            if failure is not None:
                raise RuntimeError(
                    f"Simulation stuck on turn {turn}: {failure}"
                )
            raise RuntimeError(
                f"Simulation deadlocked on turn {turn}: "
                "no drone can move"
            )
        return step

    def run(self) -> list[SimulationStep]:
        """Run the simulation until every drone is delivered.

        Returns:
            One recorded step per turn, in order.
        """
        steps: list[SimulationStep] = []
        turn = 0
        while len(self.delivered) < self.nb_drones:
            turn += 1
            steps.append(self._run_turn(turn))
        return steps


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
