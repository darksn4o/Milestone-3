"""Extraction for simple numeric and textual functions."""

import re

from core.text import coerce_value, extract_numbers, extract_quoted


def extract_numeric(name: str, params: dict[str, dict], prompt: str) -> dict[str, object] | None:
    """Extract args for numeric functions.

    Args:
        name: Function name.
        params: Parameter schema map.
        prompt: User prompt.

    Returns:
        Argument dict or None when not handled.
    """
    keys = list(params.keys())
    nums = extract_numbers(prompt)
    if name in {"fn_add_numbers", "fn_multiply_numbers"}:
        a = nums[0] if len(nums) > 0 else 0.0
        b = nums[1] if len(nums) > 1 else 0.0
        k1, k2 = (keys + ["a", "b"])[:2]
        return {k1: coerce_value(a, params.get(k1, {}).get("type", "number")),
                k2: coerce_value(b, params.get(k2, {}).get("type", "number"))}
    if name == "fn_get_square_root":
        key = keys[0] if keys else "a"
        val = nums[0] if nums else 0.0
        return {key: coerce_value(val, params.get(key, {}).get("type", "number"))}
    if name == "fn_is_even":
        key = keys[0] if keys else "n"
        val = int(nums[0]) if nums else 0
        return {key: coerce_value(val, params.get(key, {}).get("type", "integer"))}
    if name == "fn_calculate_compound_interest":
        names = (keys + ["principal", "rate", "years"])[:3]
        vals = [nums[i] if i < len(nums) else 0 for i in range(3)]
        return {k: coerce_value(v, params.get(k, {}).get("type", "number"))
                for k, v in zip(names, vals)}
    return None


def extract_textual(name: str, params: dict[str, dict], prompt: str) -> dict[str, object] | None:
    """Extract args for greet/reverse functions.

    Args:
        name: Function name.
        params: Parameter schema map.
        prompt: User prompt.

    Returns:
        Argument dict or None when not handled.
    """
    keys = list(params.keys())
    quoted = extract_quoted(prompt)
    if name == "fn_greet":
        key = keys[0] if keys else "name"
        match = re.match(r"(?i)^\s*greet\s+[\"']?(.+?)[\"']?\s*$", prompt.strip())
        value = match.group(1).strip() if match else (quoted[0] if quoted else prompt.split()[-1])
        return {key: coerce_value(value, params.get(key, {}).get("type", "string"))}
    if name == "fn_reverse_string":
        key = keys[0] if keys else "s"
        value = quoted[0] if quoted else re.sub(r"(?i)^.*reverse[^'\"]*['\"]?", "", prompt).strip().strip("'\"")
        return {key: coerce_value(value, params.get(key, {}).get("type", "string"))}
    return None
