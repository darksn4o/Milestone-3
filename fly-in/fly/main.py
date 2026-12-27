"""Command-line entry point for the Fly-in drone simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Sequence

from models import NoRouteError, SimulationStep
from parser import parse_map
from simulation import simulate, simulate_detailed
from ui import render_simulation

__all__ = ["build_parser", "main", "parse_map", "simulate"]

DEFAULT_MAP = Path(__file__).resolve().parent / "maps" / "complex.map"


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser.

    Returns:
        Parser accepting an optional map path and display
        flags.
    """
    parser = argparse.ArgumentParser(
        prog="fly_in.py",
        description=(
            "Route drones from the start hub to the end hub "
            "and print the turn-by-turn simulation."
        ),
    )
    parser.add_argument(
        "map",
        nargs="?",
        default=str(DEFAULT_MAP),
        help=(
            "path to the map file "
            "(default: maps/complex.map)"
        ),
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="print only the raw simulation output",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="disable ANSI colors in the visualization",
    )
    return parser


def _error(message: str) -> None:
    """Print a user-facing error to standard error."""
    print(f"Error: {message}", file=sys.stderr)


def _load_map(path: str) -> dict[str, Any] | None:
    """Parse ``path``, reporting any failure to standard error.

    Returns:
        The parsed mapping, or ``None`` once the error has been
        printed.
    """
    try:
        return parse_map(path)
    except FileNotFoundError as exc:
        _error(str(exc))
    except ValueError as exc:
        _error(f"invalid map: {exc}")
    return None


def _simulate_steps(mapping: dict[str, Any]) -> list[str] | None:
    """Run the simulation, reporting any failure to standard error.

    Returns:
        One output line per turn, or ``None`` once the error has
        been printed.
    """
    try:
        return simulate(mapping)
    except NoRouteError as exc:
        _error(str(exc))
    except (ValueError, RuntimeError) as exc:
        _error(f"simulation failed: {exc}")
    return None


def _detailed_steps(
    mapping: dict[str, Any],
) -> list[SimulationStep] | None:
    """Run the detailed simulation, reporting failures to stderr.

    Returns:
        One snapshot per turn, or ``None`` once the error has been
        printed.
    """
    try:
        return simulate_detailed(mapping)
    except NoRouteError as exc:
        _error(str(exc))
    except (ValueError, RuntimeError) as exc:
        _error(f"visualization failed: {exc}")
    return None


def _print_steps(steps: list[str]) -> None:
    """Print one simulation line per turn."""
    for step in steps:
        print(step)
    total_turns = len(steps)
    print(f"Total turns: {total_turns}")


def _print_result(
    mapping: dict[str, Any],
    steps: list[str],
    no_color: bool,
) -> int:
    """Print the colored visual simulation.

    Returns:
        Process exit code: 0 on success, 1 when the visualization
        fails.
    """
    del steps  # raw lines available via --plain
    detailed = _detailed_steps(mapping)
    if detailed is None:
        return 1
    colors = False if no_color else None
    print(
        render_simulation(
            detailed,
            mapping["zones"],
            mapping["connections"],
            start_hub=mapping["start_hub"],
            end_hub=mapping["end_hub"],
            colors=colors,
        )
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the simulation for the requested map.

    Args:
        argv: Command-line arguments; ``None`` reads them
            from ``sys.argv``.

    Returns:
        Process exit code: 0 on success, 1 on invalid input
        or an unsolvable map.
    """
    args = build_parser().parse_args(argv)
    mapping = _load_map(args.map)
    if mapping is None:
        return 1
    steps = _simulate_steps(mapping)
    if steps is None:
        return 1
    if args.plain:
        _print_steps(steps)
        return 0
    return _print_result(mapping, steps, args.no_color)


if __name__ == "__main__":
    sys.exit(main())
