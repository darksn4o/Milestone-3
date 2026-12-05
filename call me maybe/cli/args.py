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
    default_funcs = base_dir / "input" / "functions_definition.json"
    default_tests = base_dir / "input" / "function_calling_tests.json"
    parser = argparse.ArgumentParser(
        description="Call Me Maybe - constrained function calling"
    )
    parser.add_argument(
        "--output",
        default=None,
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
