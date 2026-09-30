import json
import re
from pathlib import Path

from llm_sdk import Small_LLM_Model

BASE_DIR = Path(__file__).parent
FUNCTIONS_PATH = BASE_DIR / "input" / "functions_definition.json"
TESTS_PATH = BASE_DIR / "input" / "function_calling_tests.json"
LOG_DIR = BASE_DIR / "log"


def build_system_prompt(functions: list[dict]) -> str:
    functions_json = json.dumps(functions, indent=2)
    return (
        "You are a function calling assistant. "
        "Based on the user's query, select the appropriate function and return the function call as JSON.\n"
        "Respond with ONLY a JSON object in this format, no other text:\n"
        '{"name": "<function_name>", "arguments": {<argument_name>: <argument_value>}}\n\n'
        "Available functions:\n"
        f"{functions_json}"
    )


def extract_first_json(text: str) -> dict | None:
    """Extract the first valid JSON object from text."""
    # Try direct parse first
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # Find first { ... } block using regex
    match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text.strip())
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None


def get_next_log_file(log_dir: Path) -> Path:
    existing = list(log_dir.glob("log*.json"))
    numbers = []
    for f in existing:
        stem = f.stem
        if stem.startswith("log"):
            try:
                num = int(stem[3:])
                numbers.append(num)
            except ValueError:
                pass
    next_num = max(numbers) + 1 if numbers else 1
    return log_dir / f"log{next_num}.json"


def main():
    with open(FUNCTIONS_PATH, "r", encoding="utf-8") as f:
        functions = json.load(f)
    with open(TESTS_PATH, "r", encoding="utf-8") as f:
        tests = json.load(f)

    print("Loading model...")
    model = Small_LLM_Model()

    system_prompt = build_system_prompt(functions)
    results = []

    for i, test in enumerate(tests, 1):
        prompt = test["prompt"]
        full_prompt = f"{system_prompt}\n\nUser query: {prompt}\n\nJSON response:"

        print(f"\n[{i}/{len(tests)}] Prompt: {prompt}")

        input_ids = model._tokenizer.encode(full_prompt, return_tensors="pt", add_special_tokens=False)
        input_ids = input_ids.to(model._device)

        import torch
        with torch.no_grad():
            output = model._model.generate(
                input_ids,
                max_new_tokens=128,
                do_sample=False,
                pad_token_id=model._tokenizer.pad_token_id,
            )

        generated_ids = output[0][input_ids.shape[1]:]
        response_text = model._tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

        # Parse the first JSON object from response (no raw output printed)
        parsed = extract_first_json(response_text)
        if parsed is not None:
            func_name = parsed.get("name", "")
            arguments = parsed.get("arguments", {})
            print(f"  Function: {func_name}")
            print(f"  Args: {json.dumps(arguments, indent=2)}")
        else:
            func_name = ""
            arguments = {}
            print(f"  Failed to parse JSON from response")

        results.append({
            "prompt": prompt,
            "name": func_name,
            "parameters": arguments,
        })

    # Save to new log file
    output_path = get_next_log_file(LOG_DIR)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to {output_path}")


if __name__ == "__main__":
    main()