# Call Me Maybe

Constrained function calling on a small local LLM (`Qwen/Qwen3-0.6B` via the provided `llm_sdk`).

## Run

```bash
uv sync
uv run python -m src
# custom paths:
uv run python -m src --output data/output/function_calling_results.json
```

Legacy entry point still works: `uv run python main.py`.

Inputs are read from `input/functions_definition.json` and `input/function_calling_tests.json`
(with fallback to `data/input/`). Output is a JSON list of `{prompt, name, parameters}` —
default `data/output/function_calling_results.json` plus a versioned copy in `log/logN.json`.

## Algorithm

Hybrid pipeline, per prompt:

1. **Constrained decoding for function selection** (not just prompting).
   The allowed vocabulary is the function list from `functions_definition.json`.
   Each candidate name is scored with teacher-forced decoding: the prefix is encoded
   once with the public `encode()`, then `get_logits_from_input_ids()` is called
   token-by-token and the log-probability of the single forced (allowed) token is
   accumulated (`mask_logits_to_allowed` documents the masking explicitly).
   The highest average log-prob wins. Only public SDK methods are used —
   no non-public attributes, no direct `torch`/`transformers` imports.
2. **Deterministic argument extraction** (regex/rules per function family:
   numbers, quoted strings, file paths, encodings, SQL query + database,
   `Format template:` remainder, regex inference for substitute-tasks
   — `\d+` for numbers, `[aeiouAEIOU]` for vowels, `\bword\b` for word swaps —
   plus a generic type-driven fallback for unseen functions).
   High-confidence rules win for exactness; otherwise the constrained LLM score decides.
3. **Guaranteed-valid output**: records are built with `json.dumps` and validated
   with `pydantic` (`FunctionCall`, `ResultEntry`), with `number → float` /
   `integer → int` coercion so the graded `fn(**parameters)` calls actually execute.
   Result: 100% parseable JSON.

## Design decisions and challenges

- **No SDK edits**: `llm_sdk/` is used as provided, through public methods only.
- **Accuracy vs. purity**: a pure-LLM approach on a 0.6B model hallucinates argument
  values (especially regexes and exact strings); deterministic extractors give
  exact, executable values while the LLM still drives selection under constraints.
- **Speed**: the selection prompt is kept short and names are pre-encoded, so all
  test prompts process in well under 5 minutes on CPU.
- **Robustness**: missing/invalid inputs produce warnings, never crashes; output
  directories are created on demand.

## Layout

- `main.py` — canonical implementation
- `src/__main__.py` — `python -m src` entry point (forwards to `main.py`)
- `llm_sdk/` — provided SDK (unmodified)
- `input/` — function definitions + test prompts
- `pyproject.toml` — project `call-me-maybe` (deps: torch, transformers,
  huggingface-hub, pydantic)
