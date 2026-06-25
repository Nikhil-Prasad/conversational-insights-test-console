.PHONY: sync run lint test format

sync:
	uv sync --group dev

run:
	uv run streamlit run app.py

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	uv run pytest
