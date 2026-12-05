"""Output writing helpers."""

import json
import sys
from pathlib import Path


def get_next_log_file(log_dir: Path) -> Path:
    """Compute next log file path.

    Args:
        log_dir: Directory for log files.

    Returns:
        Path to next logN.json.
    """
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    numbers: list[int] = []
    for item in log_dir.glob("log*.json"):
        stem = item.stem.removeprefix("log")
        if stem.isdigit():
            numbers.append(int(stem))
    next_num = max(numbers) + 1 if numbers else 1
    return log_dir / f"log{next_num}.json"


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
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        print(f"Results saved to {path}")
        return True
    except OSError as exc:
        print(f"[error] could not write {path}: {exc}", file=sys.stderr)
        return False


def save_outputs(
    results: list[dict[str, object]],
    output_arg: str | None,
    base_dir: Path,
) -> None:
    """Save results to output path and log copy.

    Args:
        results: Result records to save.
        output_arg: Optional output path from CLI.
        base_dir: Project root directory.
    """
    from io_utils.paths import default_output_path

    outputs: list[Path] = []
    if output_arg:
        outputs.append(Path(output_arg))
    else:
        outputs.append(default_output_path(base_dir))
    try:
        outputs.append(get_next_log_file(base_dir / "log"))
    except OSError:
        pass
    for out in outputs:
        write_json_file(out, results)
