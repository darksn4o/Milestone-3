"""Parser for Fly-in map files (flyin.pdf sections VI and VII.4)."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import Connection, Zone

VALID_ZONE_TYPES = frozenset(
    {"normal", "blocked", "restricted", "priority"}
)


@dataclass
class _ParseState:
    """Declarations accumulated while scanning a map file."""

    nb_drones: int | None = None
    start_hub: str | None = None
    end_hub: str | None = None
    zones: dict[str, Zone] = field(default_factory=dict)
    connections: list[Connection] = field(default_factory=list)
    seen: dict[tuple[str, str], int] = field(default_factory=dict)


def _strip_comment(line: str) -> str:
    """Remove a comment from a raw line.

    A comment starts at a ``#`` that either begins the line or is
    preceded by whitespace, so values such as ``color=#fff`` survive.

    Args:
        line: The raw line text.

    Returns:
        The line without its comment, stripped of surrounding
        whitespace.
    """
    for index, char in enumerate(line):
        if char == "#" and (index == 0 or line[index - 1].isspace()):
            return line[:index].strip()
    return line.strip()


def _metadata_block(
    raw_metadata: str,
    *,
    line_number: int,
    context: str,
) -> str:
    """Return the bracketed body of a metadata block."""
    if not (raw_metadata.startswith("[") and raw_metadata.endswith("]")):
        raise ValueError(
            f"Line {line_number}: {context} metadata must be "
            f"enclosed in brackets: {raw_metadata!r}"
        )
    inner = raw_metadata[1:-1]
    if "[" in inner or "]" in inner:
        raise ValueError(
            f"Line {line_number}: malformed {context} metadata "
            f"block: {raw_metadata!r}"
        )
    return inner


def _metadata_item(
    item: str,
    *,
    line_number: int,
    context: str,
) -> tuple[str, str]:
    """Split one ``key=value`` tag of a metadata block."""
    key, separator, value = item.partition("=")
    if not separator or not key or not value:
        raise ValueError(
            f"Line {line_number}: invalid {context} metadata "
            f"item: {item!r}"
        )
    return key, value


def _parse_metadata(
    raw_metadata: str | None,
    *,
    line_number: int,
    context: str,
) -> dict[str, str]:
    """Parse an optional ``[key=value ...]`` metadata block.

    Args:
        raw_metadata: The metadata text, or ``None`` when absent.
        line_number: Line number used in error messages.
        context: ``"zone"`` or ``"connection"`` for messages.

    Returns:
        The metadata tags as a ``key -> value`` mapping.

    Raises:
        ValueError: If the block is not properly enclosed in
            brackets or a tag is not a valid ``key=value`` pair.
    """
    if not raw_metadata:
        return {}
    inner = _metadata_block(
        raw_metadata, line_number=line_number, context=context
    )
    metadata: dict[str, str] = {}
    for item in inner.split():
        key, value = _metadata_item(
            item, line_number=line_number, context=context
        )
        metadata[key] = value
    return metadata


def _capacity_value(
    raw_value: str | None,
    *,
    line_number: int,
    field_name: str,
) -> int:
    """Return ``raw_value`` as a positive integer, 1 when absent."""
    if raw_value is None:
        return 1
    try:
        capacity = int(raw_value)
    except ValueError as exc:
        raise ValueError(
            f"Line {line_number}: {field_name} must be an "
            f"integer, got {raw_value!r}"
        ) from exc
    if capacity <= 0:
        raise ValueError(
            f"Line {line_number}: {field_name} must be "
            f"positive, got {capacity}"
        )
    return capacity


def _zone_capacity(
    metadata: dict[str, str],
    *,
    line_number: int,
    unlimited: bool,
    nb_drones: int,
) -> int:
    """Return the validated ``max_drones`` value of a zone.

    Args:
        metadata: The zone metadata tags.
        line_number: Line number used in error messages.
        unlimited: ``True`` for the start and end zones, whose
            ``max_drones`` metadata the subject ignores.
        nb_drones: Fleet size stored for unlimited zones.

    Returns:
        The zone capacity.

    Raises:
        ValueError: If ``max_drones`` is not a positive integer.
    """
    if unlimited:
        return nb_drones
    return _capacity_value(
        metadata.get("max_drones"),
        line_number=line_number,
        field_name="max_drones",
    )


def _link_capacity(
    metadata: dict[str, str],
    *,
    line_number: int,
) -> int:
    """Return the validated ``max_link_capacity`` of a connection.

    Args:
        metadata: The connection metadata tags.
        line_number: Line number used in error messages.

    Returns:
        The connection capacity.

    Raises:
        ValueError: If ``max_link_capacity`` is not a positive
            integer.
    """
    return _capacity_value(
        metadata.get("max_link_capacity"),
        line_number=line_number,
        field_name="max_link_capacity",
    )


def _zone_spec(
    body: str,
    *,
    line_number: int,
    zones: dict[str, Zone],
) -> tuple[str, int, int, str | None]:
    """Split ``<name> <x> <y> [metadata]`` and validate it."""
    parts = body.split()
    if len(parts) < 3:
        raise ValueError(
            f"Line {line_number}: expected '<name> <x> <y> "
            f"[metadata]', got {body!r}"
        )
    name, x_text, y_text = parts[0], parts[1], parts[2]
    if "-" in name:
        raise ValueError(
            f"Line {line_number}: zone names cannot contain "
            f"dashes: {name!r}"
        )
    if name in zones:
        raise ValueError(
            f"Line {line_number}: duplicate zone name: {name!r}"
        )
    try:
        x_coord = int(x_text)
        y_coord = int(y_text)
    except ValueError as exc:
        raise ValueError(
            f"Line {line_number}: zone coordinates must be "
            f"integers, got {x_text!r} {y_text!r}"
        ) from exc
    raw_metadata = " ".join(parts[3:]) if len(parts) > 3 else None
    return name, x_coord, y_coord, raw_metadata


def _zone_type(
    metadata: dict[str, str],
    *,
    line_number: int,
) -> str:
    """Return the validated ``zone`` tag of a zone."""
    zone_type = metadata.get("zone", "normal")
    if zone_type not in VALID_ZONE_TYPES:
        expected = ", ".join(sorted(VALID_ZONE_TYPES))
        raise ValueError(
            f"Line {line_number}: invalid zone type "
            f"{zone_type!r} (expected one of: {expected})"
        )
    return zone_type


def _zone_type_and_capacity(
    raw_metadata: str | None,
    *,
    line_number: int,
    nb_drones: int,
    unlimited: bool,
) -> tuple[str, int]:
    """Return the validated type and capacity of a zone."""
    metadata = _parse_metadata(
        raw_metadata, line_number=line_number, context="zone"
    )
    zone_type = _zone_type(metadata, line_number=line_number)
    max_drones = _zone_capacity(
        metadata,
        line_number=line_number,
        unlimited=unlimited,
        nb_drones=nb_drones,
    )
    return zone_type, max_drones


def _parse_zone(
    body: str,
    *,
    line_number: int,
    zones: dict[str, Zone],
    nb_drones: int,
    is_start: bool,
    is_end: bool,
) -> Zone:
    """Build a zone from a ``start_hub``, ``end_hub`` or ``hub``.

    Args:
        body: Everything after the declaration keyword.
        line_number: Line number used in error messages.
        zones: Zones declared so far, checked for uniqueness.
        nb_drones: Fleet size used as capacity of unlimited zones.
        is_start: Whether this declares the start zone.
        is_end: Whether this declares the end zone.

    Returns:
        The parsed zone.

    Raises:
        ValueError: If the declaration, the name, the coordinates
            or the metadata are invalid.
    """
    name, x_coord, y_coord, raw_metadata = _zone_spec(
        body, line_number=line_number, zones=zones
    )
    zone_type, max_drones = _zone_type_and_capacity(
        raw_metadata,
        line_number=line_number,
        nb_drones=nb_drones,
        unlimited=is_start or is_end,
    )
    return Zone(
        name=name,
        x=x_coord,
        y=y_coord,
        zone_type=zone_type,
        max_drones=max_drones,
        is_start=is_start,
        is_end=is_end,
    )


def _connection_endpoints(
    body: str,
    *,
    line_number: int,
) -> tuple[str, str]:
    """Split ``<zone1>-<zone2>`` and reject malformed pairs."""
    parts = body.split()
    if not parts:
        raise ValueError(
            f"Line {line_number}: empty connection declaration"
        )
    endpoints = parts[0]
    pieces = endpoints.split("-")
    if len(pieces) != 2 or not pieces[0] or not pieces[1]:
        raise ValueError(
            f"Line {line_number}: expected '<zone1>-<zone2>', "
            f"got {endpoints!r}"
        )
    zone_a, zone_b = pieces
    if zone_a == zone_b:
        raise ValueError(
            f"Line {line_number}: a connection cannot link a zone "
            f"to itself: {endpoints!r}"
        )
    return zone_a, zone_b


def _check_zone_declared(
    endpoint: str,
    *,
    line_number: int,
    zones: dict[str, Zone],
) -> None:
    """Reject a connection endpoint that is not declared yet."""
    if endpoint not in zones:
        raise ValueError(
            f"Line {line_number}: connection references "
            f"undeclared zone: {endpoint!r}"
        )


def _check_new_connection(
    zone_a: str,
    zone_b: str,
    *,
    line_number: int,
    seen: dict[tuple[str, str], int],
) -> None:
    """Reject a duplicate pair, recording the first declaration."""
    key = (zone_a, zone_b) if zone_a <= zone_b else (zone_b, zone_a)
    if key in seen:
        raise ValueError(
            f"Line {line_number}: duplicate connection "
            f"{zone_a}-{zone_b} (first declared on line "
            f"{seen[key]})"
        )
    seen[key] = line_number


def _parse_connection(
    body: str,
    *,
    line_number: int,
    zones: dict[str, Zone],
    seen: dict[tuple[str, str], int],
) -> Connection:
    """Build a connection from a ``connection:`` line body.

    Args:
        body: Everything after the ``connection:`` keyword.
        line_number: Line number used in error messages.
        zones: Zones declared so far.
        seen: Sorted endpoint pair to the line of its first
            declaration, used to reject duplicates.

    Returns:
        The parsed connection.

    Raises:
        ValueError: If the endpoints or the metadata are invalid,
            a zone is not yet declared, the connection is a self
            link, or the connection is a duplicate.
    """
    zone_a, zone_b = _connection_endpoints(body, line_number=line_number)
    for endpoint in (zone_a, zone_b):
        _check_zone_declared(endpoint, line_number=line_number, zones=zones)
    _check_new_connection(zone_a, zone_b, line_number=line_number, seen=seen)
    parts = body.split()
    raw_metadata = " ".join(parts[1:]) if len(parts) > 1 else None
    metadata = _parse_metadata(
        raw_metadata, line_number=line_number, context="connection"
    )
    return Connection(
        a=zone_a,
        b=zone_b,
        max_link_capacity=_link_capacity(metadata, line_number=line_number),
    )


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
