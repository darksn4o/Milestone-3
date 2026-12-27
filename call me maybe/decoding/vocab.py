"""Vocabulary helpers mapping token ids to the raw bytes they stand for."""

import json


def _byte_decoder() -> dict[str, int]:
    """Build the reverse table of the byte-level BPE alphabet.

    Byte-level tokenizers store each byte as one printable character
    (for example a space is stored as ``Ġ``).

    Returns:
        Mapping from vocabulary character to byte value.
    """
    printable = [
        *range(ord("!"), ord("~") + 1),
        *range(ord("¡"), ord("¬") + 1),
        *range(ord("®"), ord("ÿ") + 1),
    ]
    table = {chr(value): value for value in printable}
    shift = 0
    for value in range(256):
        if value not in printable:
            table[chr(256 + shift)] = value
            shift += 1
    return table


def load_vocab(vocab_path: str) -> dict[int, bytes]:
    """Load the tokenizer vocabulary as id -> bytes.

    Args:
        vocab_path: Path to vocab.json.

    Returns:
        Mapping from token id to the bytes the token stands for.

    Raises:
        ValueError: If the file is not a usable vocabulary.
    """
    with open(vocab_path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict):
        raise ValueError("vocabulary file is not a JSON object")
    table = _byte_decoder()
    vocab: dict[int, bytes] = {}
    for token, idx in raw.items():
        if token and all(char in table for char in token):
            vocab[int(idx)] = bytes(table[char] for char in token)
    if not vocab:
        raise ValueError("vocabulary file contains no tokens")
    return vocab
