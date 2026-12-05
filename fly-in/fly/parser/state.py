"""Parser state and line helpers."""

from dataclasses import dataclass, field

from models import Connection, Zone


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
