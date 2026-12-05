"""Constrained scoring for function-name selection."""

from decoding.mask import masked_logprob, tensor_to_list


def build_allowed_tokens(
    model: object,
    function_names: list[str],
) -> set[int]:
    """Collect token ids used by candidate function names.

    Args:
        model: Small_LLM_Model instance.
        function_names: Candidate names.

    Returns:
        Set of allowed token ids.
    """
    allowed: set[int] = set()
    for name in function_names:
        try:
            allowed.update(tensor_to_list(model.encode(name)))  # type: ignore[attr-defined]
        except Exception:
            continue
    return allowed


def score_name(
    model: object,
    prefix_ids: list[int],
    name_ids: list[int],
    allowed: set[int],
) -> float:
    """Score one function name with constrained teacher forcing.

    Args:
        model: Small_LLM_Model instance.
        prefix_ids: Encoded prompt prefix ids.
        name_ids: Encoded candidate function name ids.
        allowed: Allowed token ids for function names.

    Returns:
        Average masked log-probability.
    """
    if not name_ids:
        return float("-inf")
    current = list(prefix_ids)
    total = 0.0
    for token_id in name_ids:
        logits = model.get_logits_from_input_ids(current)  # type: ignore[attr-defined]
        score = masked_logprob(logits, allowed, token_id)
        if score == float("-inf"):
            return float("-inf")
        total += score
        current = current + [token_id]
    return total / len(name_ids)


def select_function(
    model: object,
    prompt: str,
    functions: list[dict[str, object]],
) -> str:
    """Select the best function name using constrained LLM scoring.

    Args:
        model: Small_LLM_Model instance.
        prompt: User prompt.
        functions: Function definition dictionaries.

    Returns:
        Selected function name.
    """
    names = [str(item["name"]) for item in functions]
    prefix = build_name_prompt(prompt, functions)
    prefix_ids = tensor_to_list(model.encode(prefix))  # type: ignore[attr-defined]
    allowed = build_allowed_tokens(model, names)
    scored: dict[str, float] = {}
    for name in names:
        name_ids = tensor_to_list(model.encode(name))  # type: ignore[attr-defined]
        scored[name] = score_name(model, prefix_ids, name_ids, allowed)
    return max(scored, key=lambda key: scored[key])


def build_name_prompt(prompt: str, functions: list[dict[str, object]]) -> str:
    """Build a short prompt for function selection.

    Args:
        prompt: User prompt.
        functions: Function definition dictionaries.

    Returns:
        Prompt string ending at the function name field.
    """
    lines = ["Select the correct function name as JSON.", "Functions:"]
    for item in functions:
        params = ", ".join((item.get("parameters") or {}).keys())  # type: ignore[union-attr]
        desc = str(item.get("description", ""))
        lines.append(f"- {item['name']}({params}): {desc}")
    lines.append(f"User: {prompt}")
    lines.append('JSON: {"name": "')
    return "\n".join(lines)
