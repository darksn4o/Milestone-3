"""Constrained value generation for function arguments."""

from decoding.mask import masked_logprob, pick_best_token, tensor_to_list
from decoding.vocab import (
    is_valid_integer_prefix,
    is_valid_number_prefix,
    token_text,
)


def _allowed_for_number(vocab: dict[int, str], partial: str, integer: bool) -> set[int]:
    """Return token ids that keep a valid number prefix.

    Args:
        vocab: Id->token map.
        partial: Current partial number string.
        integer: Whether integer-only.

    Returns:
        Allowed token ids.
    """
    allowed: set[int] = set()
    checker = is_valid_integer_prefix if integer else is_valid_number_prefix
    for idx, tok in vocab.items():
        piece = token_text(tok)
        if piece == "":
            continue
        candidate = partial + piece
        if checker(candidate):
            allowed.add(idx)
    return allowed


def generate_number(
    model: object,
    prompt_ids: list[int],
    vocab: dict[int, str],
    integer: bool = False,
    max_tokens: int = 12,
) -> str:
    """Generate a number value with constrained decoding.

    Args:
        model: Small_LLM_Model instance.
        prompt_ids: Encoded prefix ids.
        vocab: Id->token map.
        integer: Whether to enforce integer format.
        max_tokens: Max generated tokens.

    Returns:
        Generated number string.
    """
    current = list(prompt_ids)
    partial = ""
    for _ in range(max_tokens):
        logits = model.get_logits_from_input_ids(current)  # type: ignore[attr-defined]
        allowed = _allowed_for_number(vocab, partial, integer)
        if not allowed:
            break
        token_id = pick_best_token(logits, allowed)
        if token_id is None:
            break
        piece = token_text(vocab.get(token_id, ""))
        new_partial = partial + piece
        checker = is_valid_integer_prefix if integer else is_valid_number_prefix
        if not checker(new_partial):
            break
        partial = new_partial
        current = current + [token_id]
        if partial and partial[-1].isdigit():
            # stop when we have a complete simple number and next best is non-digit
            pass
    return partial or ("0" if integer else "0.0")


def score_boolean(
    model: object,
    prompt_ids: list[int],
    true_ids: list[int],
    false_ids: list[int],
) -> bool:
    """Choose boolean value by constrained token scoring.

    Args:
        model: Small_LLM_Model instance.
        prompt_ids: Encoded prefix ids.
        true_ids: Token ids for "true".
        false_ids: Token ids for "false".

    Returns:
        Boolean value.
    """
    def score(ids: list[int]) -> float:
        cur = list(prompt_ids)
        total = 0.0
        for tok in ids:
            logits = model.get_logits_from_input_ids(cur)  # type: ignore[attr-defined]
            allowed = {tok}
            total += masked_logprob(logits, allowed, tok)
            cur = cur + [tok]
        return total

    return score(true_ids) >= score(false_ids)
