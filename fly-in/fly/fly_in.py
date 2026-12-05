"""Compatibility wrapper."""

from main import build_parser, main, parse_map, simulate

__all__ = ["build_parser", "main", "parse_map", "simulate"]

if __name__ == "__main__":
    import sys
    sys.exit(main())
