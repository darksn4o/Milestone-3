"""Main processing pipeline."""

import json
import sys
from pathlib import Path
from typing import Any

from core.prompts import arguments_context, selection_context
from decoding.decoder import ConstrainedDecoder
from decoding.vocab import load_vocab
from schema.loader import load_functions, load_prompts
from schema.models import FunctionDefinition, ParameterSpec, ResultEntry


def load_decoder() -> ConstrainedDecoder | None:
    """Load the model, always on the CPU so every machine behaves the same.

    Returns:
        Ready-to-use decoder, or None on failure.
    """
    try:
        from llm_sdk import Small_LLM_Model

        model = Small_LLM_Model(device="cpu")
        vocab = load_vocab(model.get_path_to_vocab_file())
        return ConstrainedDecoder(model=model, vocab=vocab)
    except Exception as exc:
        print(f"[error] could not load model: {exc}", file=sys.stderr)
        return None


def generate_value(
    decoder: ConstrainedDecoder,
    context: str,
    spec: ParameterSpec,
) -> Any:
    """Generate one argument of the declared type.

    Args:
        decoder: Constrained decoder.
        context: Text preceding the value.
        spec: Parameter schema.

    Returns:
        Generated value.
    """
    if spec.enum:
        return decoder.choose(context, spec.enum)
    if spec.type == "boolean":
        return decoder.choose(context, [True, False])
    value = decoder.generate(context, spec.type)
    return float(value) if spec.type == "number" else value


def process_prompt(
    prompt: str,
    functions: list[FunctionDefinition],
    decoder: ConstrainedDecoder,
) -> ResultEntry:
    """Turn one prompt into a validated function call.

    Args:
        prompt: User request.
        functions: Available functions (at least one).
        decoder: Constrained decoder.

    Returns:
        Validated output record.
    """
    name = decoder.choose(
        selection_context(prompt, functions),
        [func.name for func in functions],
    )
    function = next(func for func in functions if func.name == name)
    context = arguments_context(prompt, function)
    parameters: dict[str, Any] = {}
    for key, spec in function.parameters.items():
        context += f"{json.dumps(key, ensure_ascii=False)}:"
        parameters[key] = generate_value(decoder, context, spec)
        context += f" {json.dumps(parameters[key], ensure_ascii=False)}, "
    return ResultEntry(prompt=prompt, name=name, parameters=parameters)


def run_pipeline(
    functions_path: Path,
    tests_path: Path,
) -> list[dict[str, object]]:
    """Run the full function-calling pipeline.

    Args:
        functions_path: Path to function definitions.
        tests_path: Path to prompt tests.

    Returns:
        Output records, empty when nothing could be processed.
    """
    functions = load_functions(functions_path)
    prompts = load_prompts(tests_path)
    if not functions or not prompts:
        print("[error] no valid functions or prompts", file=sys.stderr)
        return []
    print("Loading model (Qwen/Qwen3-0.6B)...", flush=True)
    decoder = load_decoder()
    if decoder is None:
        return []
    results: list[dict[str, object]] = []
    for index, prompt in enumerate(prompts, start=1):
        # !r also displays broken Unicode without crashing.
        print(f"\n[{index}/{len(prompts)}] Prompt: {prompt!r}", flush=True)
        try:
            entry = process_prompt(prompt, functions, decoder)
        except Exception as exc:
            print(f"[error] prompt #{index} failed: {exc}", file=sys.stderr)
            continue
        print(f"  Function: {entry.name}\n  Parameters: {entry.parameters}")
        results.append(entry.model_dump())
    return results
