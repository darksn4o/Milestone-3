"""Internal simulation types and small helpers."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from models import Connection

_UNLIMITED_CAPACITY = 1 << 60
_ROUTE_CANDIDATES = 5


@dataclass(frozen=True)
class _Transit:
    """A drone crossing a connection toward a restricted zone."""

    origin: str
    connection: str
    destination: str


@dataclass(frozen=True)
class _Proposal:
    """A move proposed by one drone for the current turn."""

    drone: int
    origin: str
    destination: str
    connection: str
    restricted: bool


@dataclass(frozen=True)
class _PassStats:
    """Zone and connection tallies of one resolution pass."""

    zone_out: Counter[str]
    conn_on: Counter[str]
    pending: Counter[str]
    end_occ: dict[str, int]


def _connection_name(connection: Connection) -> str:
    """Return the declared name of a connection.

    Args:
        connection: The connection as parsed from the map.

    Returns:
        The ``name1-name2`` string used in movement output.
    """
    return f"{connection.a}-{connection.b}"
