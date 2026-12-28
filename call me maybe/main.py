"""Program entry point."""

import sys
from pathlib import Path

from cli.args import parse_args
from core.pipeline import run_pipeline
from io_utils.writer import write_json_file


def execute() -> None:
    """Run the program; exit with status 1 on failure."""
    args = parse_args(Path(__file__).resolve().parent)
    try:
        results = run_pipeline(Path(args.functions), Path(args.tests))
    except KeyboardInterrupt:
        sys.exit("\n[error] interrupted")
    if not results:
        sys.exit("[error] no results generated")
    if not write_json_file(Path(args.output), results):
        sys.exit(1)


if __name__ == "__main__":
    try:
        execute()
    except BaseException as exc:
        print(f"[error] {exc}", file=sys.stderr)
        sys.exit(1)
