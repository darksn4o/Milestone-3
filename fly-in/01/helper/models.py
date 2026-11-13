from dataclasses import dataclass

@dataclass(frozen=True)
class Zone:
    name: str
    x : int 
    y : int

    zone_type: str = "normal"  
    max_drones: int = 1
    is_start: bool = False
    is_end: bool = False

@dataclass(frozen=True)
class Connection:
    a: str
    b: str
    max_link_capacity: int = 1