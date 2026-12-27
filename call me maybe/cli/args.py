"""Command-line argument parsing."""

import argparse
from pathlib import Path


def parse_args(base_dir: Path) -> argparse.Namespace:
    """Parse CLI arguments.

    Args:
        base_dir: Project root directory.

    Returns:
        Parsed namespace with resolved defaults.
    """
    data_dir = base_dir / "data"
    default_funcs = data_dir / "input" / "functions_definition.json"
    default_tests = data_dir / "input" / "function_calling_tests.json"
    default_output = data_dir / "output" / "function_calls.json"
    parser = argparse.ArgumentParser(
        description="Call Me Maybe - constrained function calling"
    )
    parser.add_argument(
        "--output",
        default=str(default_output),
        help="Output JSON path.",
    )
    parser.add_argument(
        "--functions_definition",
        "--functions",
        dest="functions",
        default=str(default_funcs),
        help="Path to functions_definition.json.",
    )
    parser.add_argument(
        "--input",
        "--tests",
        dest="tests",
        default=str(default_tests),
        help="Path to function_calling_tests.json.",
    )
    return parser.parse_args()
