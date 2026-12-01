PYTHON ?= python3

.PHONY: install run debug clean lint lint-strict test

install:
    $(PYTHON) -m pip install flake8 mypy

run:
    $(PYTHON) fly_in.py

debug:
    $(PYTHON) -m pdb fly_in.py

clean:
    find . -type d \( -name '__pycache__' -o -name '.mypy_cache' \) -exec rm -rf {} +
    find . -type f -name '*.pyc' -delete

lint:
    $(PYTHON) -m flake8 .
    $(PYTHON) -m mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
    $(PYTHON) -m flake8 .
    $(PYTHON) -m mypy . --strict

test:
    $(PYTHON) -m unittest discover -s tests -v