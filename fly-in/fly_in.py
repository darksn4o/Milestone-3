from __future__ import annotations

from pathlib import Path
from helper.parse import parse_map
from helper.simulator import simulate


def main() -> None:
    """Tiny CLI for parsing and running a sample map."""
    map_file = Path(__file__).with_name("maps").joinpath("complex.map")
    data = parse_map(map_file)
    steps = simulate(data)
    print("Simulation steps:")
    for step in steps:
        print(step)


if __name__ == "__main__":
    main()
