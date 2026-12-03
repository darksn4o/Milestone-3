"""Core data models for the Fly-in drone routing simulation."""

from dataclasses import dataclass


class NoRouteError(Exception):
    """Raised when the start hub cannot reach the end hub."""

    def __init__(self, start: str, end: str | None = None) -> None:
        """Build the message from two hub names or a ready message.

        Args:
            start: Name of the unreachable start hub, or a full message
                when ``end`` is omitted.
            end: Name of the end hub, or ``None`` to use ``start``
                verbatim as the error message.
        """
        if end is None:
            super().__init__(start)
        else:
            super().__init__(f"No valid route from {start} to {end}")


@dataclass(frozen=True)
class Zone:
    """A named zone of the drone network."""

    name: str
    x: int
    y: int
    zone_type: str = "normal"
    max_drones: int = 1
    is_start: bool = False
    is_end: bool = False


@dataclass(frozen=True)
class Connection:
    """A bidirectional link between two zones."""

    a: str
    b: str
    max_link_capacity: int = 1


@dataclass
class SimulationStep:
    """Snapshot of the simulation taken at the end of one turn.

    Attributes:
        turn: One-based turn number (matches the output line number).
        moves: Move strings of this turn, ordered by drone id.
        positions: Drone id to zone name, or to the connection name
            while the drone is in transit toward a restricted zone.
        zone_occupancy: Zone name to drone count after the turn.
        connection_occupancy: Connection name to drones in transit
            after the turn.
        delivered: Sorted ids of drones that reached the end hub.
    """

    turn: int
    moves: list[str]
    positions: dict[int, str]
    zone_occupancy: dict[str, int]
    connection_occupancy: dict[str, int]
    delivered: tuple[int, ...]
