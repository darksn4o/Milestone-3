PYTHON ?= python3

.PHONY: install run debug clean lint lint-strict test

install:
	$(PYTHON) -m pip install flake8 mypy

run:
	$(PYTHON) fly_in.py

debug:
	$(PYTHON) -m pdb fly_in.py

clean:
	$(PYTHON) -c "import shutil, pathlib; r = pathlib.Path('.'); t = [p for n in ('__pycache__', '.mypy_cache') for p in r.rglob(n) if p.is_dir()]; [shutil.rmtree(p, ignore_errors=True) for p in t]; [f.unlink(missing_ok=True) for f in r.rglob('*.pyc')]"

lint:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --strict

test:
	$(PYTHON) -m unittest discover -s tests -v
