"""Argument extraction dispatcher."""

from core.parse_complex import extract_sql_or_file, extract_template_or_regex
from core.parse_simple import extract_numeric, extract_textual
from core.text import coerce_value, extract_numbers, extract_quoted


def _generic_extract(params: dict[str, dict], prompt: str) -> dict[str, object]:
    """Fallback extraction for unknown functions.

    Args:
        params: Parameter schema map.
        prompt: User prompt.

    Returns:
        Best-effort argument dictionary.
    """
    nums = extract_numbers(prompt)
    quoted = extract_quoted(prompt)
    result: dict[str, object] = {}
    num_idx = 0
    quote_idx = 0
    for key, spec in params.items():
        kind = str(spec.get("type", "string")).lower()
        if kind in {"number", "integer"}:
            value = nums[num_idx] if num_idx < len(nums) else 0
            num_idx += 1
        elif kind == "boolean":
            value = "true" in prompt.lower()
        else:
            if quote_idx < len(quoted):
                value = quoted[quote_idx]
                quote_idx += 1
            elif num_idx < len(nums):
                value = str(nums[num_idx])
                num_idx += 1
            else:
                value = ""
        result[key] = coerce_value(value, kind)
    return result


def extract_arguments(function_def: dict[str, object], prompt: str) -> dict[str, object]:
    """Extract arguments for a selected function.

    Args:
        function_def: Function definition dictionary.
        prompt: User prompt.

    Returns:
        Dictionary of arguments.
    """
    name = str(function_def.get("name", ""))
    params = function_def.get("parameters") or {}
    if not isinstance(params, dict):
        params = {}
    for handler in (extract_numeric, extract_textual, extract_sql_or_file, extract_template_or_regex):
        result = handler(name, params, prompt)  # type: ignore[arg-type]
        if result is not None:
            return result
    return _generic_extract(params, prompt)  # type: ignore[arg-type]
