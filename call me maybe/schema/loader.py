"""Load and validate JSON input files."""

import json
import sys
from pathlib import Path

from pydantic import ValidationError

from schema.models import FunctionDefinition, PromptEntry


def _warn(message: str) -> None:
    """Print a warning on stderr.

    Args:
        message: Text to display.
    """
    print(f"[warn] {message}", file=sys.stderr)


def load_json_list(path: Path) -> list[object]:
    """Load a JSON array from disk.

    Args:
        path: JSON file path.

    Returns:
        Parsed list, or an empty list on error.
    """
    try:
        with open(path, "r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except (OSError, ValueError, RecursionError) as exc:
        _warn(f"cannot read {path}: {exc}")
        return []
    if not isinstance(data, list):
        _warn(f"expected JSON array: {path}")
        return []
    return data


def load_functions(path: Path) -> list[FunctionDefinition]:
    """Load and validate function definitions.

    Args:
        path: Path to functions_definition.json.

    Returns:
        Valid definitions; invalid or duplicated ones are skipped.
    """
    valid: dict[str, FunctionDefinition] = {}
    for index, item in enumerate(load_json_list(path), start=1):
        try:
            func = FunctionDefinition.model_validate(item)
        except ValidationError as exc:
            _warn(f"function #{index} skipped: {exc.errors()[0]['msg']}")
            continue
        if func.name in valid:
            _warn(f"function #{index} skipped: duplicate name {func.name}")
            continue
        valid[func.name] = func
    return list(valid.values())


def load_prompts(path: Path) -> list[str]:
    """Load prompt strings from test JSON.

    Args:
        path: Path to function_calling_tests.json.

    Returns:
        List of prompt strings; invalid entries are skipped.
    """
    prompts: list[str] = []
    for index, item in enumerate(load_json_list(path), start=1):
        try:
            prompts.append(PromptEntry.model_validate(item).prompt)
        except ValidationError as exc:
            _warn(f"prompt #{index} skipped: {exc.errors()[0]['msg']}")
    return prompts
