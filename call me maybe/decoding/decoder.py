"""Constrained decoding: tokens that break the output are masked."""

import json
import sys
from collections.abc import Callable
from typing import Any

import numpy as np
from pydantic import BaseModel

from decoding.grammar import GRAMMARS

# Longest value the model may write, in tokens.
MAX_TOKENS = {"string": 256, "integer": 32, "number": 32}


class ConstrainedDecoder(BaseModel):
    """Generate valid JSON values with a language model.

    Attributes:
        model: Small_LLM_Model instance (only its public API is used).
        vocab: Token id -> bytes mapping.
    """

    model: Any
    vocab: dict[int, bytes]

    def encode(self, text: str) -> list[int]:
        """Convert text to token ids.

        Args:
            text: Text to tokenize.

        Returns:
            List of token ids.
        """
        # The tokenizer rejects broken Unicode: replace it with "?".
        safe = text.encode("utf-8", "replace").decode("utf-8")
        return [int(token) for token in self.model.encode(safe)[0]]

    def next_token(
        self,
        ids: list[int],
        is_valid: Callable[[bytes], bool],
    ) -> int:
        """Pick the most likely next token that keeps the output valid.

        Args:
            ids: Token ids so far, context included.
            is_valid: Tells whether the bytes of a token can be added.

        Returns:
            Selected token id.

        Raises:
            ValueError: If no token is valid.
        """
        logits = np.array(self.model.get_logits_from_input_ids(ids))
        while logits.max() > -np.inf:
            token = int(logits.argmax())
            if token in self.vocab and is_valid(self.vocab[token]):
                return token
            logits[token] = -np.inf
        raise ValueError("no valid token")

    def choose(self, context: str, options: list[Any]) -> Any:
        """Let the model write one value out of a list of options.

        Args:
            context: Text preceding the value.
            options: Allowed values.

        Returns:
            Selected option.
        """
        ids = self.encode(context)
        text = b""
        left = {f" {json.dumps(item)},".encode(): item for item in options}
        while len(left) > 1:
            token = self.next_token(
                ids,
                lambda piece: any(o.startswith(text + piece) for o in left),
            )
            ids.append(token)
            text += self.vocab[token]
            left = {o: item for o, item in left.items() if o.startswith(text)}
        return next(iter(left.values()))

    def generate(self, context: str, kind: str) -> Any:
        """Let the model write a string, an integer or a number.

        Args:
            context: Text preceding the value.
            kind: Type name, as found in the function definition.

        Returns:
            Generated value.
        """
        partial, finished = GRAMMARS[kind]
        ids = self.encode(context)
        text = b""
        for _ in range(MAX_TOKENS[kind]):
            token = self.next_token(
                ids,
                lambda piece: bool(
                    partial.fullmatch(text + piece)
                    or finished.fullmatch(text + piece)
                ),
            )
            ids.append(token)
            text += self.vocab[token]
            match = finished.fullmatch(text)
            if match:
                return json.loads(match[1].decode("utf-8", "replace"))
        print(f"[warn] {kind} cut: too long", file=sys.stderr)
        text = text.rstrip(b"\\.") + (b'"' if kind == "string" else b"")
        return json.loads(text.decode("utf-8", "replace"))
