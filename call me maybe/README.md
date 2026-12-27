*This project has been created as part of the 42 curriculum by gnogueir.*

# Call Me Maybe

## Description

Call Me Maybe is a small function-calling engine built around the local
Qwen/Qwen3-0.6B model and the provided `llm_sdk`. It reads natural-language
prompts and produces structured JSON function calls: the name of the function to
call and its arguments, with the types declared in the function definitions.

The model is never trusted to write valid JSON by itself. Both the function name
and every argument are produced with **constrained decoding**: at each step, the
tokens that would break the JSON syntax or the schema are masked out before the
next token is selected.

## Instructions

### Install

```bash
make install   # or: uv sync
```

The first run downloads the model from Hugging Face. The model runs on the CPU,
so no GPU is needed.

### Run

```bash
make run       # or: uv run python -m src
```

By default the program reads `data/input/functions_definition.json` and
`data/input/function_calling_tests.json`, and writes
`data/output/function_calls.json`.

### Other rules

```bash
make debug
make lint
make lint-strict
make clean
```

## Algorithm explanation

Everything relies on one loop, `next_token` in `decoding/decoder.py`:

1. `get_logits_from_input_ids` returns one score per token.
2. Take the token with the best score. The vocabulary file gives its bytes.
3. If adding these bytes keeps the output valid, the token is selected.
4. Otherwise its score is set to negative infinity, and step 2 is repeated.

An invalid token can therefore never be selected. Only the meaning of "valid"
changes between the two stages.

### 1. Choosing the function

The model sees the functions with their descriptions, the request, and the
beginning of the answer: `{"name":`. A token is valid when the text is still the
beginning of at least one function name. The loop stops when a single name is
left.

Booleans and parameters with an `enum` are chosen the same way.

### 2. Generating the arguments

The program writes the keys and punctuation itself, since the schema fixes them.
The model writes each value. A token is valid when the text matches one of the two
regular expressions of the parameter type (`decoding/grammar.py`):

- **unfinished value**, such as `-`, `12.` or `"hel`: generation continues;
- **finished value**, such as `12.5,` or `"hello"`: generation stops.

Every record is finally validated with Pydantic and written by `json.dump`.

## Design decisions

- **No function-specific code.** Nothing depends on the name of a function, so
  new definitions work without any change.
- **CPU only.** `Small_LLM_Model(device="cpu")` gives the same behaviour on every
  machine. Letting the SDK select CUDA would also require `accelerate`.
- **Requests are shown as JSON strings.** The model can then copy quotes and
  backslashes, for example in Windows paths, in the form the answer needs.
- **`\b` and `\f` escapes are not allowed.** They would silently turn the regex
  `\bcat\b` into control characters.
- **Three worked examples** precede the arguments. They use functions that are
  not in the test sets.
- **Errors are not hidden.** If the model cannot be loaded, the program stops
  with an error instead of guessing.

## Performance analysis

Measured on a laptop CPU with 16 threads:

- **Moulinette:** 11/11 on the public set and 11/11 on the private set.
- **Other prompts:** 19/20 correct calls on a set of prompts and functions that was
  not used to tune the model contexts.
- **Speed:** between 2 and 3 minutes for a set of 11 prompts, model loading
  included.
- **Reliability:** token selection is deterministic, so two runs on the same
  machine give the same result.

Known limits:

- A prompt that matches no function still gets the most likely one, because the
  output format has no "none" value.
- Numbers are limited to 32 tokens and strings to 256 tokens; longer values are
  cut, with a warning.
- Supported types are `string`, `number`, `integer` and `boolean`. A function
  using another type is skipped with a warning.
- Scientific notation such as `1e10` is not supported.

## Challenges faced

- **Merged tokens.** The tokenizer has single tokens for ` -` or ` "/`. Forcing a
  space or a quote before the value made the model drop minus signs and leading
  slashes. The grammars now include the leading space.
- **Speed.** The SDK has no cache, so every token costs a full pass. Keys and
  punctuation are written without calling the model, and a name is no longer
  generated once a single candidate is left.
- **Wrong function on some requests.** Asking for the function that "best performs
  the request", after the list, worked better than asking for JSON.

## Testing strategy

- The moulinette, on its public and private sets.
- Reworded prompts, and functions absent from the moulinette.
- Edge cases: empty prompts, 400-digit numbers, emojis, broken Unicode, quotes
  and braces inside the request, very long prompts.
- Invalid inputs: missing, empty, malformed, non-UTF-8 or too deeply nested
  files, unsupported types, unwritable output path.
- `flake8` and `mypy --strict`.

## Example usage

```bash
uv run python -m src \
  --functions_definition data/input/functions_definition.json \
  --input data/input/function_calling_tests.json \
  --output data/output/function_calls.json
```

Example output entry:

```json
{
  "prompt": "What is the sum of 2 and 3?",
  "name": "fn_add_numbers",
  "parameters": {"a": 2.0, "b": 3.0}
}
```

## Resources

- Qwen3-0.6B model card: https://huggingface.co/Qwen/Qwen3-0.6B
- Hugging Face Transformers docs: https://huggingface.co/docs/transformers
- Pydantic docs: https://docs.pydantic.dev/
- JSON grammar: https://www.json.org/
- Efficient Guided Generation for LLMs: https://arxiv.org/abs/2307.09702

### AI usage

AI was used to audit the project against the subject and the evaluation scale, to
write the constrained decoder, the model contexts and the error handling, to test
them, and to draft this documentation.
