import unittest
from pathlib import Path

from fly_in import parse_map, simulate


class FlyInTests(unittest.TestCase):
    def test_parse_and_simulate(self) -> None:
        map_path = Path(__file__).resolve().parents[1] / "maps" / "basic.map"
        mapping = parse_map(map_path)
        result = simulate(mapping)
        self.assertGreater(len(result), 0)
        self.assertTrue(all("D" in step for step in result))

    def test_parse_and_simulate_complex_map(self) -> None:
        map_path = Path(__file__).resolve().parents[1] / "maps" / "complex.map"
        mapping = parse_map(map_path)
        result = simulate(mapping)
        self.assertGreater(len(result), 0)
        self.assertTrue(all("D" in step for step in result))


if __name__ == "__main__":
    unittest.main()
