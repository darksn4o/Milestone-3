"""Text extraction and type coercion helpers."""

import re


def extract_numbers(prompt: str) -> list[float]:
    """Extract numeric literals from prompt.

    Args:
        prompt: User prompt.

    Returns:
        List of numbers as floats.
    """
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", prompt)]


def extract_quoted(prompt: str) -> list[str]:
    """Extract quoted strings from prompt.

    Args:
        prompt: User prompt.

    Returns:
        Quoted string contents.
    """
    matches = re.findall(r""""([^"]*)"|'([^']*)'""", prompt)
    return [a if a else b for a, b in matches]


def coerce_value(value: object, type_name: str) -> object:
    """Coerce a value to the declared schema type.

    Args:
        value: Raw value.
        type_name: Target JSON schema type.

    Returns:
        Coerced value.
    """
    kind = (type_name or "string").lower()
    try:
        if kind == "number":
            return float(value)  # type: ignore[arg-type]
        if kind == "integer":
            return int(float(value))  # type: ignore[arg-type]
        if kind == "boolean":
            if isinstance(value, bool):
                return value
            return str(value).strip().lower() in {"true", "1", "yes"}
        if kind == "string":
            return str(value)
    except (TypeError, ValueError):
        pass
    if kind == "number":
        return 0.0
    if kind == "integer":
        return 0
    if kind == "boolean":
        return False
    return str(value)
