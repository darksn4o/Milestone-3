PYTHON ?= python3

.PHONY: test run lint

run:
	$(PYTHON) fly_in.py

test:
	$(PYTHON) -m unittest discover -s tests -v

lint:
	$(PYTHON) -m py_compile fly_in.py tests/test_fly_in.py
