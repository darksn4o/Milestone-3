"""Connection model for the Fly-in project."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Connection:
    """A bidirectional link between two zones."""

    a: str
    b: str
    max_link_capacity: int = 1
