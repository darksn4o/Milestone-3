"""Simulation snapshot model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationStep:
    """Snapshot of the simulation taken at the end of one turn.

    Attributes:
        turn: One-based turn number (matches the output line number).
        moves: Move tokens printed for this turn, in drone order.
        positions: Drone id -> zone name, or connection name in transit.
        zone_occupancy: Zone name -> number of drones inside the zone.
        connection_occupancy: Connection name -> drones in transit.
        delivered: Drone ids that reached the end hub (sorted).
    """

    turn: int
    moves: list[str]
    positions: dict[int, str]
    zone_occupancy: dict[str, int]
    connection_occupancy: dict[str, int]
    delivered: tuple[int, ...]
