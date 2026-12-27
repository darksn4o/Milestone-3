"""Output writing helper."""

import json
import sys
from pathlib import Path


def write_json_file(path: Path, data: list[dict[str, object]]) -> bool:
    """Write JSON data to disk.

    Args:
        path: Destination file.
        data: JSON-serializable payload.

    Returns:
        True on success, False on failure.
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
    except OSError as exc:
        print(f"[error] could not write {path}: {exc}", file=sys.stderr)
        return False
    print(f"\nResults saved to {path}")
    return True
