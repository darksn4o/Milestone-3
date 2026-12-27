"""Render simulation turns as colored terminal lines."""

from __future__ import annotations

from typing import Mapping, Sequence

from models import Connection, SimulationStep, Zone

from .colors import _paint, _zone_label, supports_color, _BOLD, _DIM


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
    total_turns = len(steps)
    lines.append(_paint(f"Total turns: {total_turns}", _BOLD, enabled))
    return "\n".join(lines)
