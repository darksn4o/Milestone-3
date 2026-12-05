"""Benchmark tests for the official Fly-in subject maps.

The 10 maps in maps/benchmarks/ are the official subject benchmark
maps (easy/medium/hard/challenger). Source: subject distribution,
copied from a classmate's project at Fly_In-main/maps/.
Optima from flyin.pdf section VII.6.
"""
from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any

from helper.models import SimulationStep
from helper.parse import parse_map
from helper.simulator import simulate_detailed


ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "maps" / "benchmarks"

# (relative path under maps/benchmarks, optimum turns)
BENCHMARKS: list[tuple[str, int]] = [
    ("easy/01_linear_path.txt", 4),
    ("easy/02_simple_fork.txt", 4),
    ("easy/03_basic_capacity.txt", 4),
    ("medium/01_dead_end_trap.txt", 8),
    ("medium/02_circular_loop.txt", 10),
    ("medium/03_priority_puzzle.txt", 6),
    ("hard/01_maze_nightmare.txt", 13),
    ("hard/02_capacity_hell.txt", 16),
    ("hard/03_ultimate_challenge.txt", 26),
    ("challenger/01_the_impossible_dream.txt", 43),
]


def _load(rel: str) -> dict[str, Any]:
    return parse_map(BENCH / rel)


def _assert_invariants(
    case: unittest.TestCase, mapping: dict[str, Any],
    steps: list[SimulationStep],
) -> None:
    zones = mapping["zones"]
    nb = int(mapping["nb_drones"])
    delivered: set[int] = set()
    for step in steps:
        for name, occ in step.zone_occupancy.items():
            cap = zones[name].max_drones
            case.assertGreaterEqual(occ, 0, name)
            case.assertLessEqual(occ, cap, f"{name} over capacity")
        for name, occ in step.connection_occupancy.items():
            case.assertGreaterEqual(occ, 0, name)
        now = set(step.delivered)
        case.assertTrue(delivered.issubset(now))
        delivered = now
    case.assertEqual(delivered, set(range(1, nb + 1)))


class BenchmarkMapTests(unittest.TestCase):
    """Official benchmark maps: complete, valid, within 1.25x optimum."""

    def test_all_benchmarks_within_25_percent(self) -> None:
        failures: list[str] = []
        for rel, opt in BENCHMARKS:
            mapping = _load(rel)
            try:
                steps = simulate_detailed(mapping)
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{rel}: CRASH {type(exc).__name__}: {exc}")
                continue
            _assert_invariants(self, mapping, steps)
            turns = len(steps)
            ratio = turns / opt
            if ratio > 1.25:
                failures.append(
                    f"{rel}: {turns} turns, opt {opt}, ratio {ratio:.2f}"
                )
        if failures:
            self.fail("Benchmark failures:\n" + "\n".join(failures))

    def test_benchmark_turn_counts_reported(self) -> None:
        for rel, _opt in BENCHMARKS:
            mapping = _load(rel)
            steps = simulate_detailed(mapping)
            nb = int(mapping["nb_drones"])
            self.assertEqual(
                set(steps[-1].delivered), set(range(1, nb + 1)), rel
            )


if __name__ == "__main__":
    unittest.main()
