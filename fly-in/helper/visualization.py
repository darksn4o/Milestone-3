"""Colored terminal visualization for Fly-in simulations.

Consumes the structured steps produced by
``helper.simulator.simulate_detailed`` and renders compact,
colored turn lines with full-text arrival announcements.
Colors are plain ANSI escape sequences (no external dependency)
and are disabled automatically when the output stream does not
support them.
"""
from __future__ import annotations

import os
import sys
from typing import Mapping, Sequence, TextIO

from helper.models import Connection, SimulationStep, Zone

# Terminal styles used across the renderer.
_RESET = "\033[0m"
_BOLD = "1"
_DIM = "2"
_START = "1;34"
_END = "1;35"

# Zone type -> ANSI color (used when the map has no color= tag).
_TYPE_COLORS: Mapping[str, str] = {
    "normal": "36",
    "restricted": "33",
    "priority": "32",
    "blocked": "91",
    "start": _START,
    "end": _END,
}

# color= metadata values -> ANSI colors (single-word names).
_NAMED_COLORS: Mapping[str, str] = {
    "black": "30",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "blue": "34",
    "magenta": "35",
    "cyan": "36",
    "white": "37",
    "gray": "90",
    "grey": "90",
    "brightred": "91",
    "brightgreen": "92",
    "brightyellow": "93",
    "brightblue": "94",
    "brightmagenta": "95",
    "brightcyan": "96",
}


def supports_color(
    stream: TextIO | None = None, *, forced: bool | None = None
) -> bool:
    """Decide whether ANSI colors should be emitted.

    Args:
        stream: Stream that will receive the output.  Defaults
            to ``sys.stdout``.
        forced: Explicit override; ``None`` means auto-detect.

    Returns:
        True when colored output is appropriate.
    """
    if forced is not None:
        return forced
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    if os.environ.get("TERM", "").lower() == "dumb":
        return False
    target: TextIO = sys.stdout if stream is None else stream
    try:
        return target.isatty()
    except (AttributeError, OSError, ValueError):
        return False


def _paint(text: str, style: str, enabled: bool) -> str:
    """Wrap ``text`` in an ANSI color when colors are enabled."""
    if not enabled or not style:
        return text
    return f"\033[{style}m{text}{_RESET}"


def _map_color(zone: Zone) -> str | None:
    """Return the ANSI style for the zone's color= metadata."""
    raw: object = getattr(zone, "color", None)
    if isinstance(raw, str) and raw.strip():
        key = raw.strip().lower().replace("-", "").replace("_", "")
        return _NAMED_COLORS.get(key)
    return None


def _zone_style(zone: Zone, start: str | None, end: str | None) -> str:
    """Pick the ANSI style used for a zone."""
    named = _map_color(zone)
    if zone.name == start:
        return f"{_START};{named}" if named else _START
    if zone.name == end:
        return f"{_END};{named}" if named else _END
    if named is not None:
        return named
    return _TYPE_COLORS.get(zone.zone_type, "")


def _zone_label(name: str, zones: Mapping[str, Zone],
                start: str | None, end: str | None,
                enabled: bool) -> str:
    """Color a zone name according to its type."""
    zone = zones.get(name)
    if zone is None:
        return name
    return _paint(name, _zone_style(zone, start, end), enabled)


def _format_move(move: str, zones: Mapping[str, Zone],
                 start: str | None, end: str | None,
                 enabled: bool) -> str:
    """Color the target zone inside a move token like D1-zone."""
    if "-" not in move:
        return move
    drone, target = move.split("-", 1)
    label = _zone_label(target, zones, start, end, enabled)
    return f"{drone}-{label}"


def _resolve_hubs(
    zones: Mapping[str, Zone],
    start_hub: str | None,
    end_hub: str | None,
) -> tuple[str | None, str | None]:
    """Resolve start/end hub names from args or zone flags."""
    start = start_hub
    end = end_hub
    for zone in zones.values():
        if zone.is_start and start is None:
            start = zone.name
        if zone.is_end and end is None:
            end = zone.name
    return start, end


def _arrivals(
    step: SimulationStep, previous: set[int]
) -> list[int]:
    """Return drone ids that arrived at destination this turn."""
    return [d for d in step.delivered if d not in previous]


def _arrival_note(arrived: list[int], end: str | None,
                  enabled: bool) -> str:
    """Build a full-text arrival annotation for a turn."""
    if not arrived:
        return ""
    where = f" at {end}" if end else " at destination"
    if len(arrived) == 1:
        msg = f"Drone D{arrived[0]} arrived{where}"
    else:
        names = ", ".join(f"D{d}" for d in arrived)
        msg = f"Drones {names} arrived{where}"
    return "  " + _paint(msg, _DIM, enabled)


def _render_turn(
    step: SimulationStep,
    zones: Mapping[str, Zone],
    start: str | None,
    end: str | None,
    enabled: bool,
    previous: set[int],
) -> str:
    """Render one turn as a colored move line with arrival note."""
    moves = " ".join(
        _format_move(m, zones, start, end, enabled) for m in step.moves
    )
    arrived = _arrivals(step, previous)
    return moves + _arrival_note(arrived, end, enabled)


def render_simulation(
    steps: Sequence[SimulationStep],
    zones: Mapping[str, Zone],
    connections: Sequence[Connection] = (),
    *,
    start_hub: str | None = None,
    end_hub: str | None = None,
    colors: bool | None = None,
) -> str:
    """Render the simulation as compact colored turn lines.

    The format is close to the raw simulation output, with zone
    names colored by type and a full-text arrival announcement when
    drones reach the destination.

    Args:
        steps: Structured turns from ``simulate_detailed``.
        zones: Zone definitions keyed by zone name.
        connections: Accepted for API compatibility (unused).
        start_hub: Name of the start zone; auto-detected when omitted.
        end_hub: Name of the end zone; auto-detected when omitted.
        colors: ``True``/``False`` forces colors on/off; ``None``
            auto-detects terminal support.

    Returns:
        The complete multi-line visualization.
    """
    enabled = supports_color(forced=colors)
    start, end = _resolve_hubs(zones, start_hub, end_hub)
    lines: list[str] = []
    previous: set[int] = set()
    for step in steps:
        lines.append(
            _render_turn(step, zones, start, end, enabled, previous)
        )
        previous = set(step.delivered)
    lines.append(_paint("All drones reached the destination.", _BOLD, enabled))
    return "\n".join(lines)
