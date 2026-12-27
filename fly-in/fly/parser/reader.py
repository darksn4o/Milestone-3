"""Map file reader and dispatcher."""

from pathlib import Path
from typing import Any

from .connection_parser import _parse_connection
from .state import _ParseState, _strip_comment
from .zone_parser import _parse_zone


def _apply_nb_drones(
    body: str,
    *,
    line_number: int,
    state: _ParseState,
) -> None:
    """Validate the ``nb_drones`` line and record the fleet size."""
    if state.nb_drones is not None:
        raise ValueError(
            f"Line {line_number}: duplicate nb_drones "
            f"declaration"
        )
    try:
        count = int(body)
    except ValueError as exc:
        raise ValueError(
            f"Line {line_number}: nb_drones must be an "
            f"integer, got {body!r}"
        ) from exc
    if count <= 0:
        raise ValueError(
            f"Line {line_number}: nb_drones must be "
            f"positive, got {count}"
        )
    state.nb_drones = count


def _apply_hub(
    keyword: str,
    body: str,
    *,
    line_number: int,
    nb_drones: int,
    state: _ParseState,
) -> None:
    """Declare a hub zone and record it under its keyword role."""
    is_start = keyword == "start_hub"
    is_end = keyword == "end_hub"
    if is_start and state.start_hub is not None:
        raise ValueError(
            f"Line {line_number}: exactly one start_hub "
            f"declaration is allowed"
        )
    if is_end and state.end_hub is not None:
        raise ValueError(
            f"Line {line_number}: exactly one end_hub "
            f"declaration is allowed"
        )
    zone = _parse_zone(
        body,
        line_number=line_number,
        zones=state.zones,
        nb_drones=nb_drones,
        is_start=is_start,
        is_end=is_end,
    )
    # No two zones may occupy the same board position: start, end and hubs
    # must all have unique (x, y) coordinates.
    for existing in state.zones.values():
        if existing.x == zone.x and existing.y == zone.y:
            raise ValueError(
                f"Line {line_number}: zone {zone.name!r} at "
                f"({zone.x}, {zone.y}) overlaps zone {existing.name!r}; "
                f"each zone must have unique coordinates"
            )
    state.zones[zone.name] = zone
    if is_start:
        state.start_hub = zone.name
    elif is_end:
        state.end_hub = zone.name


def _apply_connection(
    body: str,
    *,
    line_number: int,
    state: _ParseState,
) -> None:
    """Parse a ``connection`` line and append it to the results."""
    state.connections.append(
        _parse_connection(
            body,
            line_number=line_number,
            zones=state.zones,
            seen=state.seen,
        )
    )


def _handle_line(
    raw_line: str,
    *,
    line_number: int,
    state: _ParseState,
) -> None:
    """Scan one raw map line and apply its declaration to ``state``."""
    line = _strip_comment(raw_line)
    if not line:
        return
    keyword, _, body = line.partition(":")
    keyword = keyword.strip()
    body = body.strip()
    if keyword == "nb_drones":
        _apply_nb_drones(body, line_number=line_number, state=state)
        return
    nb_drones = state.nb_drones
    if nb_drones is None:
        raise ValueError(
            f"Line {line_number}: the first declaration must "
            f"be 'nb_drones: <positive_integer>'"
        )
    if keyword in ("start_hub", "end_hub", "hub"):
        _apply_hub(
            keyword,
            body,
            line_number=line_number,
            nb_drones=nb_drones,
            state=state,
        )
    elif keyword == "connection":
        _apply_connection(body, line_number=line_number, state=state)
    else:
        raise ValueError(
            f"Line {line_number}: unsupported line: {line!r}"
        )


def _validate_declarations(
    state: _ParseState,
    *,
    last_line: int,
) -> None:
    """Reject a map that never declared every required section."""
    if state.nb_drones is None:
        raise ValueError(
            f"Line {last_line}: missing nb_drones declaration"
        )
    if state.start_hub is None:
        raise ValueError(
            f"Line {last_line}: missing start_hub declaration"
        )
    if state.end_hub is None:
        raise ValueError(
            f"Line {last_line}: missing end_hub declaration"
        )


def parse_map(path: str | Path) -> dict[str, Any]:
    """Parse a Fly-in map file and validate its structure.

    Implements the map format of flyin.pdf section VI and the
    parser constraints of section VII.4: ``nb_drones`` must come
    first, exactly one ``start_hub`` and one ``end_hub`` are
    required, zone names are unique, connections may only link
    previously declared zones, and capacities must be positive.
    A syntactically valid but unsolvable map is accepted.

    Args:
        path: Path of the map file to read.

    Returns:
        A mapping with the keys ``nb_drones``, ``start_hub``,
        ``end_hub``, ``zones`` and ``connections``.

    Raises:
        FileNotFoundError: If the map file does not exist.
        ValueError: If the map is invalid; the message always
            names the line and the cause.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Map file not found: {file_path}")

    state = _ParseState()
    last_line = 1
    lines = file_path.read_text(encoding="utf-8").splitlines()

    for line_number, raw_line in enumerate(lines, start=1):
        last_line = line_number
        _handle_line(raw_line, line_number=line_number, state=state)

    _validate_declarations(state, last_line=last_line)

    return {
        "nb_drones": state.nb_drones,
        "start_hub": state.start_hub,
        "end_hub": state.end_hub,
        "zones": state.zones,
        "connections": state.connections,
    }
