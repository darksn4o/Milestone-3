"""Test suite for Fly-in (audit issue #10: test coverage).

Covers map parsing (flyin.pdf sections VI and VII.4), simulation
behavior, movement and capacity rules (VII.1-VII.3), the exact output
format (VII.5), the benchmark turn counts (VII.6), the terminal
visualization and the command-line interface.

Run with::

    py -m unittest discover -s tests -v
"""

import re
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

from helper.graph import build_graph, shortest_path
from helper.models import Connection, NoRouteError, SimulationStep, Zone
from helper.parse import parse_map
from helper.simulator import Simulation, simulate, simulate_detailed
from helper.visualization import render_simulation

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
MAPS = ROOT / "maps"

# The exact simulation output of maps/basic.map in PDF VII.5 format.
BASIC_OUTPUT = [
    "D1-A",
    "D1-B D2-A",
    "D1-G D2-B",
    "D2-G",
]

# PDF VII.3 queueing example: a capacity-1 connection leads to a
# restricted zone, either with spare capacity or at its default
# capacity of 1.  Both maps get the same legal five-turn schedule;
# turn 2 starts the second crossing on the connection the first
# arrival just freed and turn 3 lands it while the first drone
# vacates the zone in that same turn (VII.3: "a space vacated this
# turn is available to another drone during that same turn").
QUEUE_LEGAL_FIVE = [
    "D1-A-R",
    "D1-R D2-A-R",
    "D1-B D2-R",
    "D1-G D2-B",
    "D2-G",
]

# One move: D<id>-<zone> or D<id>-<zone1-zone2> while in flight.
# Underscores are allowed because the official benchmark maps name
# zones such as ``waiting_area1`` (the parser rejects only dashes
# and spaces in a zone name).
_MOVE_RE = re.compile(r"D\d+-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)?")
_LINE_NUMBER_RE = re.compile(r"^Line \d+:")

# Maps whose simulation output is checked for well-formedness.
SIMULATED_MAPS = [
    ("basic.map", MAPS),
    ("complex.map", MAPS),
    ("restricted_single.map", FIXTURES),
    ("restricted_queue.map", FIXTURES),
    ("restricted_queue_cap2.map", FIXTURES),
    ("fork_distribute.map", FIXTURES),
    ("fork_priority.map", FIXTURES),
    ("two_way.map", FIXTURES),
    ("blocked_alt.map", FIXTURES),
    ("capacity_column.map", FIXTURES),
    ("valid_comments.map", FIXTURES),
    ("start_capacity_ignored.map", FIXTURES),
    ("benchmarks/easy/01_linear_path.txt", MAPS),
    ("benchmarks/easy/02_simple_fork.txt", MAPS),
    ("benchmarks/easy/03_basic_capacity.txt", MAPS),
    ("benchmarks/medium/01_dead_end_trap.txt", MAPS),
    ("benchmarks/medium/02_circular_loop.txt", MAPS),
    ("benchmarks/medium/03_priority_puzzle.txt", MAPS),
    ("benchmarks/hard/01_maze_nightmare.txt", MAPS),
    ("benchmarks/hard/02_capacity_hell.txt", MAPS),
    ("benchmarks/hard/03_ultimate_challenge.txt", MAPS),
    (
        "benchmarks/challenger/01_the_impossible_dream.txt",
        MAPS,
    ),
]

# Official benchmark maps of flyin.pdf section VII.6 with the
# optimal turn count published in that table.
BENCHMARK_OPTIMA = [
    ("benchmarks/easy/01_linear_path.txt", 4),
    ("benchmarks/easy/02_simple_fork.txt", 4),
    ("benchmarks/easy/03_basic_capacity.txt", 4),
    ("benchmarks/medium/01_dead_end_trap.txt", 8),
    ("benchmarks/medium/02_circular_loop.txt", 10),
    ("benchmarks/medium/03_priority_puzzle.txt", 6),
    ("benchmarks/hard/01_maze_nightmare.txt", 13),
    ("benchmarks/hard/02_capacity_hell.txt", 16),
    ("benchmarks/hard/03_ultimate_challenge.txt", 26),
    ("benchmarks/challenger/01_the_impossible_dream.txt", 43),
]


def load_fixture(name: str) -> dict[str, Any]:
    """Parse a map file from ``tests/fixtures``.

    Args:
        name: Fixture file name including the ``.map`` suffix.

    Returns:
        The parsed map as returned by ``parse_map``.
    """
    return parse_map(FIXTURES / name)


def load_repo_map(name: str) -> dict[str, Any]:
    """Parse a map file from the repository's ``maps`` directory.

    Args:
        name: Map file name including the ``.map`` suffix.

    Returns:
        The parsed map as returned by ``parse_map``.
    """
    return parse_map(MAPS / name)


def check_capacities_respected(
    case: unittest.TestCase,
    mapping: dict[str, Any],
    steps: list[SimulationStep],
) -> None:
    """Assert no step exceeds a zone or connection capacity.

    Shared by the shipped-map suite and the official benchmark
    suite so both judge capacity violations the same way.

    Args:
        case: Test case reporting the failed assertion.
        mapping: Parsed map providing the capacity limits.
        steps: One recorded step per simulation turn.
    """
    zones: dict[str, Zone] = mapping["zones"]
    connections: list[Connection] = mapping["connections"]
    for step in steps:
        for name, count in step.zone_occupancy.items():
            case.assertGreaterEqual(count, 0, (step.turn, name))
            case.assertLessEqual(
                count,
                zones[name].max_drones,
                (step.turn, name, count),
            )
        for connection in connections:
            conn_name = f"{connection.a}-{connection.b}"
            used = step.connection_occupancy[conn_name]
            case.assertLessEqual(
                used,
                connection.max_link_capacity,
                (step.turn, conn_name, used),
            )


class ParseValidMapsTests(unittest.TestCase):
    """Parsing of valid maps (audit: basic/complex map parsing)."""

    def test_basic_map_structure(self) -> None:
        """The shipped basic map parses with the expected shape."""
        mapping = load_repo_map("basic.map")
        self.assertEqual(mapping["nb_drones"], 2)
        self.assertEqual(mapping["start_hub"], "S")
        self.assertEqual(mapping["end_hub"], "G")
        zones: dict[str, Zone] = mapping["zones"]
        self.assertEqual(sorted(zones), ["A", "B", "G", "S"])
        self.assertTrue(zones["S"].is_start)
        self.assertTrue(zones["G"].is_end)
        connections: list[Connection] = mapping["connections"]
        pairs = {(c.a, c.b) for c in connections}
        self.assertEqual(
            pairs, {("S", "A"), ("A", "B"), ("B", "G")}
        )
        self.assertTrue(
            all(c.max_link_capacity == 1 for c in connections)
        )

    def test_complex_map_structure(self) -> None:
        """The shipped complex map parses with every zone and tag."""
        mapping = load_repo_map("complex.map")
        self.assertEqual(mapping["nb_drones"], 3)
        zones: dict[str, Zone] = mapping["zones"]
        self.assertEqual(len(zones), 8)
        expected = {
            "S": ("normal", 3),
            "A": ("normal", 1),
            "B": ("priority", 2),
            "C": ("restricted", 1),
            "D": ("normal", 1),
            "E": ("normal", 2),
            "F": ("priority", 1),
            "G": ("normal", 3),
        }
        for name, (zone_type, capacity) in expected.items():
            self.assertEqual(zones[name].zone_type, zone_type, name)
            self.assertEqual(zones[name].max_drones, capacity, name)
        # max_drones on start/end hubs is ignored: the fleet size is
        # stored instead (unlimited capacity).
        self.assertEqual(zones["S"].max_drones, 3)
        self.assertEqual(zones["G"].max_drones, 3)
        connections: list[Connection] = mapping["connections"]
        self.assertEqual(len(connections), 11)
        by_pair = {
            frozenset((c.a, c.b)): c for c in connections
        }
        self.assertEqual(
            by_pair[frozenset(("B", "E"))].max_link_capacity, 2
        )

    def test_comments_and_blank_lines_ignored(self) -> None:
        """Comments, blank lines and color metadata are accepted."""
        mapping = load_fixture("valid_comments.map")
        self.assertEqual(mapping["nb_drones"], 1)
        zones: dict[str, Zone] = mapping["zones"]
        self.assertEqual(sorted(zones), ["A", "G", "S"])
        # color= is accepted but not stored on the Zone dataclass.
        self.assertFalse(hasattr(zones["A"], "color"))
        self.assertEqual(zones["A"].zone_type, "normal")
        self.assertEqual(simulate(mapping), ["D1-A", "D1-G"])

    def test_start_and_end_capacity_ignored(self) -> None:
        """Invalid max_drones on start/end hubs is not an error."""
        mapping = load_fixture("start_capacity_ignored.map")
        zones: dict[str, Zone] = mapping["zones"]
        # max_drones=0 on the start and max_drones=-5 on the end are
        # ignored: both hubs store the fleet size instead.
        self.assertEqual(zones["S"].max_drones, 3)
        self.assertEqual(zones["G"].max_drones, 3)
        steps = simulate_detailed(mapping)
        # The end zone accepts all three drones despite the tag.
        self.assertEqual(steps[-1].zone_occupancy["G"], 3)
        self.assertEqual(steps[-1].delivered, (1, 2, 3))

    def test_disconnected_map_is_valid_to_parse(self) -> None:
        """A valid but unsolvable map parses without error."""
        mapping = load_fixture("disconnected.map")
        self.assertEqual(mapping["nb_drones"], 2)
        zones: dict[str, Zone] = mapping["zones"]
        self.assertEqual(sorted(zones), ["A", "B", "G", "S"])
        connections: list[Connection] = mapping["connections"]
        self.assertEqual(len(connections), 2)


class ParseErrorTests(unittest.TestCase):
    """Every invalid map raises ValueError naming line and cause."""

    def assert_parse_error(
        self, fixture: str, *fragments: str
    ) -> None:
        """Assert a fixture fails to parse with a lined message.

        Args:
            fixture: Fixture file name including ``.map``.
            fragments: Substrings the error message must contain.
        """
        with self.assertRaises(ValueError) as context:
            load_fixture(fixture)
        message = str(context.exception)
        self.assertRegex(message, _LINE_NUMBER_RE)
        for fragment in fragments:
            self.assertIn(fragment, message, message)

    def test_invalid_nb_drones_zero(self) -> None:
        """nb_drones must be a positive integer."""
        self.assert_parse_error(
            "invalid_nb_drones_zero.map",
            "Line 1: nb_drones must be positive, got 0",
        )

    def test_invalid_nb_drones_negative(self) -> None:
        """Negative drone counts are rejected."""
        self.assert_parse_error(
            "invalid_nb_drones_negative.map",
            "Line 1: nb_drones must be positive, got -2",
        )

    def test_invalid_nb_drones_not_integer(self) -> None:
        """Non-integer drone counts are rejected."""
        self.assert_parse_error(
            "invalid_nb_drones_text.map",
            "Line 1: nb_drones must be an integer, got 'many'",
        )

    def test_nb_drones_must_come_first(self) -> None:
        """The first declaration must be nb_drones."""
        self.assert_parse_error(
            "invalid_nb_drones_not_first.map",
            "Line 1: the first declaration must be",
        )

    def test_missing_start_hub(self) -> None:
        """A map without a start_hub is rejected."""
        self.assert_parse_error(
            "invalid_missing_start.map",
            "Line 4: missing start_hub declaration",
        )

    def test_missing_end_hub(self) -> None:
        """A map without an end_hub is rejected."""
        self.assert_parse_error(
            "invalid_missing_end.map",
            "Line 4: missing end_hub declaration",
        )

    def test_duplicate_zone_name(self) -> None:
        """Zone names must be unique across all declarations."""
        self.assert_parse_error(
            "invalid_duplicate_zone.map",
            "Line 4: duplicate zone name: 'A'",
        )

    def test_zone_name_with_dash(self) -> None:
        """Zone names may not contain dashes."""
        self.assert_parse_error(
            "invalid_zone_name_dash.map",
            "Line 3: zone names cannot contain dashes: 'bad-name'",
        )

    def test_zone_name_with_space(self) -> None:
        """Zone names may not contain spaces (fails coordinates)."""
        self.assert_parse_error(
            "invalid_zone_name_space.map",
            "Line 3: zone coordinates must be integers",
        )

    def test_undefined_connection_zone(self) -> None:
        """Connections may only link previously declared zones."""
        self.assert_parse_error(
            "invalid_connection_undeclared.map",
            "Line 5: connection references undeclared zone: 'Zzz'",
        )

    def test_self_connection(self) -> None:
        """A connection may not link a zone to itself."""
        self.assert_parse_error(
            "invalid_self_connection.map",
            "Line 4: a connection cannot link a zone to itself",
        )

    def test_duplicate_connection_both_directions(self) -> None:
        """a-b and b-a are the same connection and a duplicate."""
        self.assert_parse_error(
            "invalid_duplicate_connection.map",
            "Line 7: duplicate connection G-A "
            "(first declared on line 6)",
        )

    def test_invalid_zone_type(self) -> None:
        """Zone types are limited to the four spec values."""
        self.assert_parse_error(
            "invalid_zone_type.map",
            "Line 3: invalid zone type 'weird'",
            "blocked, normal, priority, restricted",
        )

    def test_zero_max_drones(self) -> None:
        """max_drones must be a positive integer."""
        self.assert_parse_error(
            "invalid_max_drones_zero.map",
            "Line 3: max_drones must be positive, got 0",
        )

    def test_negative_max_drones(self) -> None:
        """Negative max_drones is rejected."""
        self.assert_parse_error(
            "invalid_max_drones_negative.map",
            "Line 3: max_drones must be positive, got -3",
        )

    def test_zero_max_link_capacity(self) -> None:
        """max_link_capacity must be a positive integer."""
        self.assert_parse_error(
            "invalid_link_capacity_zero.map",
            "Line 4: max_link_capacity must be positive, got 0",
        )

    def test_negative_max_link_capacity(self) -> None:
        """Negative max_link_capacity is rejected."""
        self.assert_parse_error(
            "invalid_link_capacity_negative.map",
            "Line 4: max_link_capacity must be positive, got -1",
        )

    def test_metadata_must_be_bracketed(self) -> None:
        """An unterminated metadata block is rejected."""
        self.assert_parse_error(
            "invalid_metadata_unbalanced.map",
            "Line 3: zone metadata must be enclosed in brackets",
        )

    def test_metadata_must_not_nest(self) -> None:
        """Nested brackets inside metadata are rejected."""
        self.assert_parse_error(
            "invalid_metadata_nested.map",
            "Line 3: malformed zone metadata block",
        )

    def test_metadata_items_need_key_value(self) -> None:
        """Every metadata item must be a key=value pair."""
        self.assert_parse_error(
            "invalid_metadata_item.map",
            "Line 3: invalid zone metadata item: 'zone'",
        )

    def test_legacy_zone_keyword_rejected(self) -> None:
        """The removed legacy zone: keyword is a parse error."""
        self.assert_parse_error(
            "invalid_legacy_zone_line.map",
            "Line 3: unsupported line: 'zone: A 1 0'",
        )

    def test_every_error_message_names_a_line(self) -> None:
        """All invalid fixtures report their line number."""
        fixtures = sorted(FIXTURES.glob("invalid_*.map"))
        self.assertGreaterEqual(len(fixtures), 20)
        for path in fixtures:
            with self.subTest(fixture=path.name):
                with self.assertRaises(ValueError) as context:
                    parse_map(path)
                self.assertRegex(
                    str(context.exception), _LINE_NUMBER_RE
                )


class PathfindingTests(unittest.TestCase):
    """Graph construction and route search behavior."""

    def test_blocked_zones_excluded_from_graph(self) -> None:
        """The graph can neither enter nor cross a blocked zone."""
        mapping = load_fixture("blocked_alt.map")
        zones: dict[str, Zone] = mapping["zones"]
        connections: list[Connection] = mapping["connections"]
        graph = build_graph(zones, connections)
        self.assertNotIn("X", graph)
        for neighbours in graph.values():
            self.assertTrue(
                all(name != "X" for name, _ in neighbours)
            )

    def test_no_route_error_has_exact_message(self) -> None:
        """A disconnected graph raises NoRouteError, not ValueError."""
        mapping = load_fixture("disconnected.map")
        zones: dict[str, Zone] = mapping["zones"]
        connections: list[Connection] = mapping["connections"]
        graph = build_graph(zones, connections)
        with self.assertRaises(NoRouteError) as context:
            shortest_path(graph, "S", "G")
        self.assertEqual(
            str(context.exception),
            "No valid route from S to G",
        )
        self.assertNotIsInstance(context.exception, ValueError)

    def test_blocked_only_map_reports_no_route(self) -> None:
        """A map solvable only through a blocked zone is unsolvable."""
        mapping = load_fixture("blocked_only.map")
        with self.assertRaises(NoRouteError) as context:
            simulate(mapping)
        self.assertEqual(
            str(context.exception),
            "No valid route from S to G",
        )


class SimulationBehaviorTests(unittest.TestCase):
    """Movement rules of flyin.pdf sections VII.1-VII.3."""

    def test_normal_move_costs_one_turn(self) -> None:
        """A normal move arrives on the very same turn."""
        mapping = load_repo_map("basic.map")
        steps = simulate_detailed(mapping)
        self.assertEqual(steps[0].moves, ["D1-A"])
        self.assertEqual(steps[0].positions[1], "A")

    def test_restricted_crossing_costs_two_turns(self) -> None:
        """Entering a restricted zone takes exactly two turns."""
        mapping = load_fixture("restricted_single.map")
        lines = simulate(mapping)
        self.assertEqual(lines, ["D1-S-R", "D1-R", "D1-G"])
        steps = simulate_detailed(mapping)
        # Turn 1: on the connection.  Turn 2: arrival in R.
        self.assertEqual(steps[0].positions[1], "S-R")
        self.assertEqual(steps[0].connection_occupancy["S-R"], 1)
        self.assertEqual(steps[1].positions[1], "R")
        self.assertEqual(steps[1].connection_occupancy["S-R"], 0)

    def test_origin_decremented_once_during_transit(self) -> None:
        """The origin zone loses the drone exactly once (at start)."""
        mapping = load_fixture("restricted_single.map")
        steps = simulate_detailed(mapping)
        # The origin is decremented when the crossing starts and is
        # untouched when the drone lands on the far side.
        self.assertEqual(
            [step.zone_occupancy["S"] for step in steps],
            [0, 0, 0],
        )
        self.assertEqual(
            [step.zone_occupancy["R"] for step in steps],
            [0, 1, 0],
        )

    def test_zone_capacity_serializes_single_file(self) -> None:
        """Drones queue through a capacity-1 zone, one per turn."""
        mapping = load_fixture("capacity_column.map")
        self.assertEqual(
            simulate(mapping),
            [
                "D1-A",
                "D1-G D2-A",
                "D2-G D3-A",
                "D3-G",
            ],
        )

    def test_start_and_end_capacity_unlimited(self) -> None:
        """All drones share the start hub and may all reach the end."""
        mapping = load_fixture("capacity_column.map")
        zones: dict[str, Zone] = mapping["zones"]
        simulation = Simulation(
            zones,
            mapping["connections"],
            mapping["nb_drones"],
            mapping["start_hub"],
            mapping["end_hub"],
        )
        # Three drones start in a zone whose declared max_drones=1
        # default is overridden: start hubs hold the whole fleet.
        self.assertEqual(simulation.zone_occ["S"], 3)
        steps = simulation.run()
        self.assertEqual(steps[-1].zone_occupancy["G"], 3)
        self.assertEqual(steps[-1].delivered, (1, 2, 3))

    def test_priority_branch_preferred(self) -> None:
        """Equal-length routing prefers the priority zone."""
        mapping = load_fixture("fork_priority.map")
        lines = simulate(mapping)
        self.assertEqual(lines, ["D1-P", "D1-G"])
        self.assertTrue(all("N" not in line for line in lines))

    def test_drones_distributed_across_fork(self) -> None:
        """Two drones take two different branches of a fork."""
        mapping = load_fixture("fork_distribute.map")
        lines = simulate(mapping)
        self.assertEqual(lines, ["D1-A D2-B", "D1-G D2-G"])

    def test_blocked_zone_never_used(self) -> None:
        """No move ever enters or crosses a blocked zone."""
        mapping = load_fixture("blocked_alt.map")
        lines = simulate(mapping)
        self.assertEqual(lines, ["D1-A", "D1-G"])
        self.assertNotIn("X", "\n".join(lines))
        steps = simulate_detailed(mapping)
        for step in steps:
            self.assertEqual(step.zone_occupancy["X"], 0)
            self.assertNotIn("X", step.positions.values())

    def test_simultaneous_move_decided_from_start_of_turn(
        self,
    ) -> None:
        """A drone may enter a zone another drone vacates that turn.

        At the start of turn 2 zone A holds D1; D2 may still enter it
        because D1's departure is decided from the same start-of-turn
        state and applied simultaneously.
        """
        mapping = load_fixture("capacity_column.map")
        steps = simulate_detailed(mapping)
        self.assertEqual(steps[0].zone_occupancy["A"], 1)
        self.assertEqual(steps[1].moves, ["D1-G", "D2-A"])
        self.assertEqual(steps[1].zone_occupancy["A"], 1)

    def test_delivered_drones_monotone(self) -> None:
        """The delivered set never shrinks across turns."""
        for name, directory in (
            ("basic.map", MAPS),
            ("complex.map", MAPS),
            ("two_way.map", FIXTURES),
        ):
            with self.subTest(map=name):
                mapping = parse_map(directory / name)
                steps = simulate_detailed(mapping)
                previous: set[int] = set()
                for step in steps:
                    current = set(step.delivered)
                    self.assertTrue(previous <= current)
                    previous = current
                self.assertEqual(
                    previous, set(range(1, mapping["nb_drones"] + 1))
                )

    def test_two_way_conflict_resolved_within_capacity(self) -> None:
        """Opposite plans on a diamond never breach capacity."""
        mapping = load_fixture("two_way.map")
        self.assertEqual(
            simulate(mapping),
            [
                "D1-U D2-V",
                "D1-G D2-G D3-U D4-V",
                "D3-G D4-G",
            ],
        )

    def test_opposite_directions_share_link_capacity(self) -> None:
        """Two drones crossing the same link in opposite directions

        are limited by the single max_link_capacity=1 of that link:
        only the lower-id drone is allowed to cross this turn.
        """
        zones = {
            "S": Zone(name="S", x=0, y=0, is_start=True),
            "U": Zone(name="U", x=1, y=1, max_drones=2),
            "V": Zone(name="V", x=1, y=-1, max_drones=2),
            "G": Zone(name="G", x=2, y=0, is_end=True),
        }
        connections = [
            Connection(a="S", b="U"),
            Connection(a="S", b="V"),
            Connection(a="U", b="V", max_link_capacity=1),
            Connection(a="U", b="G"),
            Connection(a="V", b="G"),
        ]
        simulation = Simulation(zones, connections, 2, "S", "G")
        # D1 sits at U and wants to enter V while D2 sits at V and
        # wants to enter U: opposite crossings of U-V this turn.
        simulation.positions = {1: "U", 2: "V"}
        simulation.zone_occ = {"S": 0, "U": 1, "V": 1, "G": 0}
        simulation.routes = {1: ["U", "V", "G"], 2: ["V", "U", "G"]}
        simulation.route_index = {1: 0, 2: 0}
        step = simulation._attempt_turn(1)
        self.assertIsNotNone(step)
        assert step is not None
        self.assertEqual(step.moves, ["D1-V"])
        self.assertEqual(step.zone_occupancy["V"], 2)
        self.assertNotIn("D2-U", step.moves)


class SimulationCapacityTests(unittest.TestCase):
    """Zone and connection capacities are never exceeded."""

    def assert_capacities_respected(
        self,
        mapping: dict[str, Any],
        steps: list[SimulationStep],
    ) -> None:
        """Assert no step exceeds a zone or connection capacity.

        Args:
            mapping: Parsed map providing the capacity limits.
            steps: One recorded step per simulation turn.
        """
        check_capacities_respected(self, mapping, steps)

    def test_capacities_respected_on_all_simulated_maps(
        self,
    ) -> None:
        """Every shipped and fixture map stays within capacity."""
        for name, directory in SIMULATED_MAPS:
            with self.subTest(map=name):
                mapping = parse_map(directory / name)
                steps = simulate_detailed(mapping)
                self.assert_capacities_respected(mapping, steps)

    def test_restricted_transit_occupies_connection(self) -> None:
        """A drone in flight counts against link capacity until it

        lands on the restricted destination.
        """
        mapping = load_fixture("restricted_queue_cap2.map")
        steps = simulate_detailed(mapping)
        self.assertEqual(
            [step.connection_occupancy["A-R"] for step in steps],
            [1, 1, 0, 0, 0],
        )


class SimulationErrorTests(unittest.TestCase):
    """Unsolvable maps and frozen worlds fail loudly."""

    def test_disconnected_map_raises_no_route_error(self) -> None:
        """A disconnected graph reports NoRouteError, clearly."""
        mapping = load_fixture("disconnected.map")
        with self.assertRaises(NoRouteError) as context:
            simulate(mapping)
        self.assertEqual(
            str(context.exception),
            "No valid route from S to G",
        )
        self.assertNotIsInstance(context.exception, ValueError)

    def test_deadlock_raises_runtime_error(self) -> None:
        """A frozen world raises RuntimeError after re-routing.

        A natural deadlock could not be produced by any generated
        map (see the report), so the frozen state is forced: every
        drone's route is reduced to its current zone (no next hop)
        and re-routing is neutralized.  The engine must still fail
        loudly instead of looping forever.
        """
        mapping = load_fixture("capacity_column.map")
        simulation = Simulation(
            mapping["zones"],
            mapping["connections"],
            mapping["nb_drones"],
            mapping["start_hub"],
            mapping["end_hub"],
        )
        for drone in range(1, simulation.nb_drones + 1):
            simulation.routes[drone] = [simulation.positions[drone]]

        def _keep_frozen() -> None:
            """Leave the exhausted routes untouched."""

        # mypy cannot verify instance-level method shadowing; the
        # stub is intentional so the frozen state survives re-routing.
        setattr(simulation, "_reroute_all", _keep_frozen)
        with self.assertRaises(RuntimeError) as context:
            simulation.run()
        self.assertIn("deadlocked", str(context.exception))
        self.assertIn("no drone can move", str(context.exception))


class OutputFormatTests(unittest.TestCase):
    """Exact PDF VII.5 output format."""

    def test_basic_output_byte_for_byte(self) -> None:
        """One line per turn, single spaces, D<id>-<target>."""
        mapping = load_repo_map("basic.map")
        self.assertEqual(simulate(mapping), BASIC_OUTPUT)

    def test_turns_are_one_based(self) -> None:
        """SimulationStep.turn numbers start at 1."""
        mapping = load_repo_map("basic.map")
        steps = simulate_detailed(mapping)
        self.assertEqual(
            [step.turn for step in steps],
            [1, 2, 3, 4],
        )

    def test_non_moving_drones_omitted(self) -> None:
        """Drones that do not move are absent from the line."""
        mapping = load_repo_map("basic.map")
        lines = simulate(mapping)
        self.assertEqual(lines[0], "D1-A")
        self.assertNotIn("D2", lines[0])
        self.assertNotIn("D1", lines[3])

    def test_every_output_line_is_well_formed(self) -> None:
        """All moves match the spec format, one move per drone."""
        for name, directory in SIMULATED_MAPS:
            with self.subTest(map=name):
                mapping = parse_map(directory / name)
                lines = simulate(mapping)
                self.assertTrue(lines)
                for line in lines:
                    self.assertEqual(line, line.strip(), line)
                    self.assertNotIn("  ", line, line)
                    ids = []
                    for move in line.split(" "):
                        self.assertTrue(
                            _MOVE_RE.fullmatch(move), move
                        )
                        ids.append(move.split("-", 1)[0])
                    self.assertEqual(
                        len(ids), len(set(ids)), line
                    )


class RestrictedQueueLeadTests(unittest.TestCase):
    """PDF VII.3 queueing onto a restricted connection.

    Both fixtures queue two drones behind a capacity-1 connection
    leading to a restricted zone: one with spare zone capacity and
    one at the default capacity of 1.  Both must print the exact
    five-turn schedule of section VII.3, where the connection is
    freed on the arrival turn and a space vacated in a turn is
    available to another drone during that same turn.
    """

    def test_crossing_starts_on_arrival_turn_when_zone_allows(
        self,
    ) -> None:
        """With capacity in the restricted zone the second drone

        starts crossing on the very turn the first one lands, which
        is exactly the schedule printed in PDF VII.3.
        """
        mapping = load_fixture("restricted_queue_cap2.map")
        lines = simulate(mapping)
        self.assertEqual(lines, QUEUE_LEGAL_FIVE)
        # Turn 2: D1 lands in R and D2 starts crossing A-R at the
        # same time - the connection was freed by the arrival.
        self.assertEqual(lines[1], "D1-R D2-A-R")

    def test_legal_five_turn_schedule_for_capacity_one_zone(
        self,
    ) -> None:
        """A capacity-1 restricted zone also solves in five turns.

        Expected (legal, 5 turns)::

            1: D1-A-R
            2: D1-R D2-A-R   <- connection freed on the arrival
                               turn (VII.3); D1 vacates R on turn 3
                               so D2's landing fits capacity 1
            3: D1-B D2-R
            4: D1-G D2-B
            5: D2-G

        The engine must anticipate the landing turn: D2 starts its
        crossing on turn 2 because the drones already in R leave it
        on the turn D2 lands (VII.3: a space vacated this turn is
        available to another drone during that same turn).
        """
        mapping = load_fixture("restricted_queue.map")
        self.assertEqual(simulate(mapping), QUEUE_LEGAL_FIVE)

    def test_capacity_one_schedule_frees_space_same_turn(self) -> None:
        """Both VII.3 mechanisms appear in the fixed schedule.

        Turn 2 starts D2's crossing on the connection D1's arrival
        just freed, and turn 3 lands D2 in R in the very turn D1
        leaves it, so the capacity-1 zone never holds two drones at
        the end of a turn and the connection stays within its cap.
        """
        mapping = load_fixture("restricted_queue.map")
        steps = simulate_detailed(mapping)
        self.assertEqual(steps[1].moves, ["D1-R", "D2-A-R"])
        self.assertEqual(steps[1].connection_occupancy["A-R"], 1)
        self.assertEqual(steps[2].moves, ["D1-B", "D2-R"])
        self.assertEqual(
            [step.zone_occupancy["R"] for step in steps],
            [0, 1, 1, 0, 0],
        )
        self.assertEqual(
            [step.connection_occupancy["A-R"] for step in steps],
            [1, 1, 0, 0, 0],
        )


class VisualizationTests(unittest.TestCase):
    """Terminal visualization (audit: visual representation)."""

    def render_basic(self, colors: bool | None) -> str:
        """Render the basic map simulation to a string.

        Args:
            colors: ``True``/``False`` forces ANSI on/off.

        Returns:
            The complete visualization text.
        """
        mapping = load_repo_map("basic.map")
        steps = simulate_detailed(mapping)
        return render_simulation(
            steps,
            mapping["zones"],
            mapping["connections"],
            start_hub=mapping["start_hub"],
            end_hub=mapping["end_hub"],
            colors=colors,
        )

    def test_render_contains_turns_and_moves(self) -> None:
        """Per-turn move lines are present in the output."""
        text = self.render_basic(colors=False)
        self.assertIn("D1-A", text)
        self.assertIn("D1-B D2-A", text)
        self.assertIn("D1-G D2-B", text)
        self.assertIn("D2-G", text)

    def test_render_announces_arrivals_and_summary(self) -> None:
        """Arrival announcements and final summary are shown."""
        text = self.render_basic(colors=False)
        self.assertIn("arrived at G", text)
        self.assertIn("D1", text)
        self.assertIn("D2", text)
        self.assertIn(
            "All drones reached the destination.",
            text,
        )

    def test_render_restricted_crossing_shows_connection(self) -> None:
        """A restricted crossing shows the connection name."""
        mapping = load_fixture("restricted_single.map")
        steps = simulate_detailed(mapping)
        text = render_simulation(
            steps,
            mapping["zones"],
            mapping["connections"],
            start_hub=mapping["start_hub"],
            end_hub=mapping["end_hub"],
            colors=False,
        )
        self.assertIn("D1-S-R", text)
        self.assertIn("D1-R", text)
        self.assertIn("All drones reached the destination.", text)

    def test_no_ansi_codes_when_colors_disabled(self) -> None:
        """colors=False must not emit a single escape sequence."""
        text = self.render_basic(colors=False)
        self.assertNotIn("\033", text)

    def test_ansi_codes_emitted_when_colors_enabled(self) -> None:
        """colors=True paints the output with ANSI sequences."""
        text = self.render_basic(colors=True)
        self.assertIn("\033[", text)

    def test_import_has_no_side_effects(self) -> None:
        """Importing the module prints nothing and exits cleanly."""
        result = subprocess.run(
            [sys.executable, "-c", "import helper.visualization"],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")


class CommandLineTests(unittest.TestCase):
    """fly_in.py CLI behavior (kept few and fast)."""

    def run_cli(
        self, *arguments: str
    ) -> subprocess.CompletedProcess[str]:
        """Run fly_in.py with the given arguments.

        Args:
            *arguments: Command-line arguments after the script.

        Returns:
            The captured completed process.
        """
        return subprocess.run(
            [sys.executable, "fly_in.py", *arguments],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )

    def test_plain_output_for_basic_map(self) -> None:
        """--plain prints only the raw simulation lines."""
        result = self.run_cli("maps/basic.map", "--plain")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            BASIC_OUTPUT + ["Total turns: 4"],
        )
        self.assertEqual(result.stderr, "")

    def test_missing_map_file_fails_gracefully(self) -> None:
        """A missing file exits 1 with a message, no traceback."""
        result = self.run_cli("maps/does_not_exist.map")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error: Map file not found", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_invalid_map_fails_with_line_number(self) -> None:
        """An invalid map exits 1 naming the offending line."""
        result = self.run_cli(
            "tests/fixtures/invalid_zone_type.map"
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "Error: invalid map: Line 3: invalid zone type",
            result.stderr,
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_default_map_prints_visualization(
        self,
    ) -> None:
        """With no arguments the default map renders the visual."""
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("D1-A", result.stdout)
        self.assertIn(
            "All drones reached the destination.",
            result.stdout,
        )


class BenchmarkTests(unittest.TestCase):
    """Turn counts against flyin.pdf section VII.6."""

    def test_basic_map_reaches_pdf_optimum(self) -> None:
        """maps/basic.map is the PDF benchmark "Linear path with 2

        drones: Optimum = 4 turns" and must solve in exactly 4.
        """
        lines = simulate(load_repo_map("basic.map"))
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines, BASIC_OUTPUT)

    def test_complex_map_matches_known_good_count(self) -> None:
        """complex.map is not one of the ten PDF benchmark maps

        (3 drones matches no row of the VII.6 table), so no optimum
        is published for it.  The current known-good count is 7
        turns; assert it exactly so any change in turn count is
        noticed and re-evaluated against the 1.25x rule for real
        benchmark maps.
        """
        lines = simulate(load_repo_map("complex.map"))
        self.assertEqual(len(lines), 7)


class OfficialBenchmarkTests(unittest.TestCase):
    """The ten official benchmark maps (flyin.pdf section VII.6).

    Each map must simulate to completion without raising, deliver
    the whole fleet within 1.25x the optimum published in section
    VII.6, keep every zone and connection within its capacity and
    never enter a blocked zone.
    """

    def load_benchmark(self, name: str) -> dict[str, Any]:
        """Parse an official benchmark map.

        Args:
            name: Path of the map relative to ``maps``.

        Returns:
            The parsed map as returned by ``parse_map``.
        """
        return parse_map(MAPS / name)

    def assert_all_delivered(
        self,
        mapping: dict[str, Any],
        steps: list[SimulationStep],
    ) -> None:
        """Assert the run ended with every drone at the end hub.

        Args:
            mapping: Parsed map providing the fleet size.
            steps: One recorded step per simulation turn.
        """
        nb_drones = int(mapping["nb_drones"])
        self.assertTrue(steps, "the simulation produced no turn")
        self.assertEqual(
            steps[-1].delivered,
            tuple(range(1, nb_drones + 1)),
        )

    def assert_within_budget(
        self,
        name: str,
        steps: list[SimulationStep],
        optimum: int,
    ) -> None:
        """Assert the run stays within 1.25x the published optimum.

        Args:
            name: Benchmark map name, quoted on failure.
            steps: One recorded step per simulation turn.
            optimum: Optimal turn count of PDF section VII.6.
        """
        turns = len(steps)
        # turns <= 1.25 * optimum  <=>  4 * turns <= 5 * optimum,
        # written with integers so the bound is exact.
        self.assertLessEqual(
            4 * turns,
            5 * optimum,
            f"{name}: {turns} turns vs optimum {optimum} "
            f"({turns / optimum:.3f}x, limit 1.25x)",
        )

    def assert_blocked_never_used(
        self,
        mapping: dict[str, Any],
        steps: list[SimulationStep],
    ) -> None:
        """Assert no step ever occupies or stands on a blocked zone.

        None of the ten official maps declares a blocked zone, so
        the loop is empty today; it keeps the suite honest for any
        map added to the benchmark set later.

        Args:
            mapping: Parsed map declaring the blocked zones.
            steps: One recorded step per simulation turn.
        """
        zones: dict[str, Zone] = mapping["zones"]
        blocked = [
            name
            for name, zone in zones.items()
            if zone.zone_type == "blocked"
        ]
        for step in steps:
            for name in blocked:
                self.assertEqual(
                    step.zone_occupancy[name], 0, (step.turn, name)
                )
                self.assertNotIn(
                    name, step.positions.values(), step.turn
                )

    def test_benchmark_maps_solve_within_the_budget(self) -> None:
        """Every official map completes within 1.25x its optimum."""
        for name, optimum in BENCHMARK_OPTIMA:
            with self.subTest(map=name):
                mapping = self.load_benchmark(name)
                steps = simulate_detailed(mapping)
                self.assert_all_delivered(mapping, steps)
                check_capacities_respected(self, mapping, steps)
                self.assert_blocked_never_used(mapping, steps)
                self.assert_within_budget(name, steps, optimum)


if __name__ == "__main__":
    unittest.main()
