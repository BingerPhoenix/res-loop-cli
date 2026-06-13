.PHONY: install test lint fmt

install:
	pip install -e ".[dev]"

test:
	python -m pytest -q

lint:
	ruff check .

fmt:
	ruff format .
