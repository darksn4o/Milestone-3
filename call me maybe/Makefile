.PHONY: install run debug clean lint lint-strict

install:
	uv sync

run:
	uv run python -m src

debug:
	uv run python -m pdb main.py

clean:
	rm -rf __pycache__ src/__pycache__ core/__pycache__ decoding/__pycache__ schema/__pycache__ io_utils/__pycache__ cli/__pycache__ llm_sdk/__pycache__ .mypy_cache .pytest_cache
	rm -rf data/output

lint: install
	uv run flake8 --extend-exclude .venv,data,llm_sdk .
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	uv run flake8 --extend-exclude .venv,data,llm_sdk .
	uv run mypy . --strict
