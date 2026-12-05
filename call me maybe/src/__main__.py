"""Entry point for ``python -m src``."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from main import execute  # noqa: E402


def run() -> None:
    """Execute the project CLI."""
    execute()


if __name__ == "__main__":
    run()
