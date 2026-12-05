"""Connection line parsing and validation."""

from models import Connection, Zone

from .metadata import _link_capacity, _parse_metadata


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
