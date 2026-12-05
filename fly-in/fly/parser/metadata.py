"""Metadata and capacity parsing helpers."""


VALID_ZONE_TYPES = {"normal", "restricted", "priority", "blocked"}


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
