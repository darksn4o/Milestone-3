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
from typing import Mapping, TextIO

from models import Zone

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
