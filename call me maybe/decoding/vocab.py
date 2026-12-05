"""Vocabulary helpers for constrained token validation."""

import json
from pathlib import Path


def load_vocab(vocab_path: str) -> dict[int, str]:
    """Load tokenizer vocabulary as id -> token text.

    Args:
        vocab_path: Path to vocab.json.

    Returns:
        Mapping from token id to token string.
    """
    with open(vocab_path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    vocab: dict[int, str] = {}
    if isinstance(raw, dict):
        for token, idx in raw.items():
            if isinstance(idx, int):
                vocab[idx] = str(token)
    return vocab


def token_text(token: str) -> str:
    """Normalize a BPE token piece to plain text.

    Args:
        token: Raw token from vocab.

    Returns:
        Readable token text.
    """
    return token.replace("Ġ", " ").replace("▁", " ")


def is_valid_number_prefix(text: str) -> bool:
    """Check whether text is a valid partial JSON number.

    Args:
        text: Candidate number text.

    Returns:
        True when the text can still become a valid number.
    """
    if text == "":
        return True
    allowed = set("0123456789eE+-.")
    if any(ch not in allowed for ch in text):
        return False
    # Simple state check.
    if text.count(".") > 1:
        return False
    if text.count("e") + text.count("E") > 1:
        return False
    return True


def is_valid_integer_prefix(text: str) -> bool:
    """Check whether text is a valid partial integer.

    Args:
        text: Candidate integer text.

    Returns:
        True when valid as integer prefix.
    """
    if text == "":
        return True
    if text[0] == "-":
        return len(text) == 1 or text[1:].isdigit()
    return text.isdigit()
