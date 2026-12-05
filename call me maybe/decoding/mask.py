"""Logit masking helpers for constrained decoding."""

import math


def tensor_to_list(value: object) -> list[int]:
    """Convert an encoded tensor-like value to token ids.

    Args:
        value: Value returned by ``Small_LLM_Model.encode``.

    Returns:
        Flat list of token ids.
    """
    data = value.tolist()  # type: ignore[attr-defined]
    if isinstance(data, list) and data and isinstance(data[0], list):
        return [int(item) for item in data[0]]
    if isinstance(data, list):
        return [int(item) for item in data]
    return [int(data)]


def masked_logprob(
    logits: list[float],
    allowed: set[int],
    token_id: int,
) -> float:
    """Compute log-prob of token_id within allowed set.

    Args:
        logits: Raw logits from the model.
        allowed: Allowed token ids for this step.
        token_id: Target token id.

    Returns:
        Log-probability of ``token_id`` under the masked distribution.
    """
    if token_id not in allowed or token_id < 0 or token_id >= len(logits):
        return float("-inf")
    selected = [idx for idx in allowed if 0 <= idx < len(logits)]
    if not selected:
        return float("-inf")
    max_logit = max(logits[idx] for idx in selected)
    denom = sum(math.exp(logits[idx] - max_logit) for idx in selected)
    return (logits[token_id] - max_logit) - math.log(denom)


def pick_best_token(logits: list[float], allowed: set[int]) -> int | None:
    """Pick highest-logit token among allowed ids.

    Args:
        logits: Raw logits from the model.
        allowed: Allowed token ids.

    Returns:
        Best token id, or ``None`` when unavailable.
    """
    best_id: int | None = None
    best_val = float("-inf")
    for idx in allowed:
        if 0 <= idx < len(logits) and logits[idx] > best_val:
            best_val = logits[idx]
            best_id = idx
    return best_id
