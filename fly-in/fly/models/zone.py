"""Zone model for the Fly-in project."""

from dataclasses import dataclass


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
