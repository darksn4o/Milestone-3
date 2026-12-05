"""Path resolution helpers."""

from pathlib import Path


def resolve_input_paths(
    functions_arg: str,
    tests_arg: str,
    base_dir: Path,
) -> tuple[Path, Path]:
    """Resolve input paths with data/input priority.

    Args:
        functions_arg: Functions path from CLI.
        tests_arg: Tests path from CLI.
        base_dir: Project root directory.

    Returns:
        Tuple of (functions_path, tests_path).
    """
    func_path = Path(functions_arg)
    tests_path = Path(tests_arg)
    default_func = (base_dir / "input" / "functions_definition.json").resolve()
    default_tests = (base_dir / "input" / "function_calling_tests.json").resolve()
    alt_func = base_dir / "data" / "input" / "functions_definition.json"
    alt_tests = base_dir / "data" / "input" / "function_calling_tests.json"
    if func_path.resolve() == default_func and alt_func.exists():
        func_path = alt_func
    if tests_path.resolve() == default_tests and alt_tests.exists():
        tests_path = alt_tests
    return func_path, tests_path


def default_output_path(base_dir: Path) -> Path:
    """Return default output path used by the evaluation scale.

    Args:
        base_dir: Project root directory.

    Returns:
        Default output JSON path.
    """
    return base_dir / "data" / "output" / "function_calling_results.json"
