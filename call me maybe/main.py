"""Program entry point."""

from pathlib import Path

from cli.args import parse_args
from core.pipeline import run_pipeline
from io_utils.paths import resolve_input_paths
from io_utils.writer import save_outputs


def execute() -> None:
    """Run the CLI pipeline end-to-end."""
    base_dir = Path(__file__).resolve().parent
    args = parse_args(base_dir)
    functions_path, tests_path = resolve_input_paths(
        args.functions,
        args.tests,
        base_dir,
    )
    results = run_pipeline(functions_path, tests_path)
    if not results:
        print("[error] no results generated", flush=True)
        raise SystemExit(1)
    save_outputs(results, args.output, base_dir)


if __name__ == "__main__":
    execute()
