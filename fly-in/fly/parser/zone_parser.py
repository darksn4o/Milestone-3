"""Zone line parsing and validation."""

from models import Zone

from .metadata import VALID_ZONE_TYPES, _parse_metadata, _zone_capacity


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
