"""Load and validate JSON input files."""

import json
import sys
from pathlib import Path

from schema.models import FunctionDefinition


def load_json_list(path: Path) -> list[object]:
    """Load a JSON array from disk.

    Args:
        path: JSON file path.

    Returns:
        Parsed list, or an empty list on error.
    """
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        print(f"[warn] missing file: {path}", file=sys.stderr)
        return []
    except (json.JSONDecodeError, OSError) as exc:
        print(f"[warn] invalid input {path}: {exc}", file=sys.stderr)
        return []
    if not isinstance(data, list):
        print(f"[warn] expected JSON array: {path}", file=sys.stderr)
        return []
    return data


def load_functions(path: Path) -> list[dict[str, object]]:
    """Load and validate function definitions.

    Args:
        path: Path to functions_definition.json.

    Returns:
        List of validated function dictionaries.
    """
    valid: list[dict[str, object]] = []
    for item in load_json_list(path):
        try:
            func = FunctionDefinition.model_validate(item)
            valid.append(func.model_dump())
        except Exception as exc:
            print(f"[warn] bad function def: {exc}", file=sys.stderr)
    return valid


def load_prompts(path: Path) -> list[str]:
    """Load prompt strings from test JSON.

    Args:
        path: Path to function_calling_tests.json.

    Returns:
        List of prompt strings.
    """
    prompts: list[str] = []
    for item in load_json_list(path):
        if isinstance(item, dict) and "prompt" in item:
            prompts.append(str(item["prompt"]))
        elif isinstance(item, str):
            prompts.append(item)
    return prompts
