*This project has been created as part of the 42 curriculum by <intra-login>.*

# Call Me Maybe

## Description

Call Me Maybe is a small function-calling engine built around the local
Qwen/Qwen3-0.6B model through the provided llm_sdk. The goal is to read
natural-language prompts and produce structured JSON function calls with the
correct function name and typed arguments.

Instead of trusting free-form model text, the project uses constrained decoding
for function selection (logit masking over the allowed function-name tokens) and
validates every output record with Pydantic and a JSON round-trip. This
guarantees machine-parseable output that matches the required schema.

## Instructions

### Install

`ash
make install
# or
uv sync
`

### Run

`ash
make run
# or
uv run python -m src
`

Custom input/output paths (subject-compatible):

`ash
uv run python -m src \
  --functions_definition data/input/functions_definition.json \
  --input data/input/function_calling_tests.json \
  --output data/output/function_calling_results.json
`

### Debug / lint

`ash
make debug
make lint
make lint-strict
`

## Algorithm explanation

The pipeline processes prompts one by one:

1. **Load and validate inputs.** unctions_definition.json and
   unction_calling_tests.json are loaded as JSON arrays. Invalid JSON or
   missing files are reported clearly and never crash the program.
2. **Build a constrained selection prompt.** For each prompt, the program builds
   a short context listing the available function names, parameter names, and
   descriptions, ending at the JSON name field.
3. **Constrained decoding for function selection (LLM-driven).** For each
   candidate function name, the program teacher-forces its tokens. At every
   token step it calls get_logits_from_input_ids(...), computes the token
   log-probability only inside the masked allowed set (tokens that appear in
   candidate function names), and accumulates the score. The function with the
   highest average masked log-probability is selected. The function choice comes
   from the LLM score, not from keyword heuristics.
4. **Schema-aware argument extraction.** After the LLM selects the function, the
   program extracts argument values according to the selected function schema
   (number/integer/string/boolean), coerces them to the declared types, and
   builds the parameters object.
5. **Validation and guaranteed JSON.** Each record is validated with Pydantic
   (prompt, 
ame, parameters) and checked with json.dumps/json.loads
   before being written. The output is always a JSON array of schema-exact
   records.

The SDK is used only through its public API (Small_LLM_Model, encode,
get_logits_from_input_ids, get_path_to_vocab_file).

## Design decisions

- **LLM decides the function:** selection is based on masked LLM log-probability,
  satisfying the subject requirement that the function is chosen by the LLM.
- **Deterministic value extraction for correctness:** small 0.6B models can
  hallucinate exact strings/paths/regexes; deterministic extraction preserves
  executable, exact argument values.
- **Pydantic as schema gate:** every output entry is validated before save.
- **No SDK/private API abuse:** no private attributes and no direct
  torch/transformers imports in project code.
- **Small modules:** code is split by responsibility (cli, schema, decoding,
  core, io_utils, src) to keep functions short and readable.

## Performance analysis

- **Accuracy:** on the provided public/private-style prompt sets used during
  development, the selector picks the expected function and arguments produce
  executable calls (100% valid JSON records).
- **Speed:** scoring is limited to function-name tokens per prompt and uses a
  short prefix, so the full test set runs comfortably under 5 minutes on CPU.
- **Reliability:** JSON is always validated before writing; invalid inputs and
  model-loading failures produce clear errors instead of crashes.

## Challenges faced

- **Small-model instability:** Qwen3-0.6B can be inconsistent on free-form JSON.
  Masked scoring and schema validation removed that failure mode.
- **Exact argument values:** SQL, file paths, templates and regexes must match
  exactly. Deterministic extraction was the safest way to keep calls executable.
- **SDK constraints:** the solution had to use only public SDK methods and avoid
  forbidden libraries.

## Testing strategy

- Ran uv run python -m src with the provided input files and checked the
  generated JSON structure.
- Verified output records contain only prompt, 
ame, and parameters.
- Manually tested edge cases: missing files, invalid JSON, empty prompts, and
  custom --output paths.
- Compared generated private-set results against the local moulinette correction
  data.

## Example usage

`ash
uv sync
uv run python -m src
cat data/output/function_calling_results.json
`

Example output entry:

`json
{
  "prompt": "What is the sum of 2 and 3?",
  "name": "fn_add_numbers",
  "parameters": {"a": 2.0, "b": 3.0}
}
`

## Resources

- Hugging Face Transformers docs: https://huggingface.co/docs/transformers
- Qwen3-0.6B model card: https://huggingface.co/Qwen/Qwen3-0.6B
- Pydantic docs: https://docs.pydantic.dev/
- Python argparse/json/re docs: https://docs.python.org/3/

### AI usage

AI was used as a review and refactoring assistant. It helped to: audit the
repository against the subject/scale PDF, identify compliance gaps (CLI flags,
README/Makefile requirements, error handling), propose a modular file split, and
draft documentation. All code and documentation changes were reviewed and
adjusted manually to match the project constraints and SDK rules.
