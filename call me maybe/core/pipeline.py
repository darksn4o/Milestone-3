"""Main processing pipeline."""

import json
import sys
from pathlib import Path

from core.extractor import extract_arguments
from decoding.scorer import select_function
from decoding.vocab import load_vocab
from schema.loader import load_functions, load_prompts
from schema.models import FunctionCall, ResultEntry


def load_model() -> object | None:
    """Load the Small_LLM_Model safely.

    Returns:
        Model instance or None on failure.
    """
    try:
        from llm_sdk import Small_LLM_Model

        return Small_LLM_Model()
    except Exception as exc:
        print(f"[error] could not load model: {exc}", file=sys.stderr)
        return None


def load_vocab_safe(model: object | None) -> dict[int, str]:
    """Load vocabulary through the SDK when available.

    Args:
        model: Model instance.

    Returns:
        Vocab map or empty dict.
    """
    if model is None:
        return {}
    try:
        vocab_path = model.get_path_to_vocab_file()  # type: ignore[attr-defined]
        vocab = load_vocab(str(vocab_path))
        print(f"[info] vocab loaded: {len(vocab)} tokens")
        return vocab
    except Exception as exc:
        print(f"[warn] vocab unavailable: {exc}", file=sys.stderr)
        return {}


def choose_function(
    model: object | None,
    prompt: str,
    functions: list[dict[str, object]],
) -> str:
    """Choose function name using the LLM when possible.

    Args:
        model: Model instance.
        prompt: User prompt.
        functions: Function definitions.

    Returns:
        Selected function name.
    """
    if not functions:
        return ""
    if model is None:
        print("[warn] no model loaded; cannot select with LLM", file=sys.stderr)
        return str(functions[0]["name"])
    try:
        return select_function(model, prompt, functions)
    except Exception as exc:
        print(f"[warn] LLM selection failed: {exc}", file=sys.stderr)
        return str(functions[0]["name"])
def process_prompt(
    prompt: str,
    functions: list[dict[str, object]],
    model: object | None,
) -> dict[str, object]:
    """Process one prompt into a validated output record.

    Args:
        prompt: User prompt.
        functions: Function definitions.
        model: Model instance.

    Returns:
        Validated output record.
    """
    chosen = choose_function(model, prompt, functions)
    func_def = next((f for f in functions if f.get("name") == chosen), None)
    if func_def is None and functions:
        func_def = functions[0]
        chosen = str(func_def.get("name", ""))
    arguments = extract_arguments(func_def or {"name": chosen, "parameters": {}}, prompt)
    try:
        call = FunctionCall(name=chosen, arguments=arguments)
        entry = ResultEntry(prompt=prompt, name=call.name, parameters=call.arguments)
        record = entry.model_dump()
        json.loads(json.dumps(record))
        return record
    except Exception as exc:
        print(f"[warn] invalid record: {exc}", file=sys.stderr)
        return {"prompt": prompt, "name": chosen, "parameters": {}}


def run_pipeline(
    functions_path: Path,
    tests_path: Path,
) -> list[dict[str, object]]:
    """Run the full function-calling pipeline.

    Args:
        functions_path: Path to function definitions.
        tests_path: Path to prompt tests.

    Returns:
        List of output records.
    """
    functions = load_functions(functions_path)
    prompts = load_prompts(tests_path)
    if not functions:
        print("[error] no valid functions loaded", file=sys.stderr)
    if not prompts:
        print("[error] no prompts loaded", file=sys.stderr)
        return []
    print("Loading model (Qwen/Qwen3-0.6B)...")
    model = load_model()
    load_vocab_safe(model)
    results: list[dict[str, object]] = []
    for index, prompt in enumerate(prompts, start=1):
        print(f"\n[{index}/{len(prompts)}] Prompt: {prompt}")
        record = process_prompt(prompt, functions, model)
        print(f"  Function: {record['name']}")
        results.append(record)
    return results
