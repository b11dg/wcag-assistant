.DEFAULT_GOAL := help
.PHONY: help install install-all lint format test ingest index eval chat serve

help:
	@echo "install      Install core runtime + dev dependencies"
	@echo "install-all  Install core + dev + all extras (llm, retrieval)"
	@echo "lint         Run ruff lint checks"
	@echo "format       Run ruff formatter"
	@echo "test         Run the test suite"
	@echo "ingest       Build the corpus from W3C sources (M1)"
	@echo "index        Build the LanceDB + BM25 index (M2)"
	@echo "eval         Run the evaluation harness (M5)"
	@echo "chat         Terminal chat over the built index (M4)"
	@echo "serve        Run the FastAPI app with autoreload (M6)"

install:
	uv sync --all-groups

install-all:
	uv sync --all-groups --all-extras

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	uv run pytest

ingest:
	uv run python -m wcag_assistant.ingest

index:
	uv run python -m wcag_assistant.index.build

eval:
	uv run python -m evals.run_evals

chat:
	uv run python -m wcag_assistant.generation

serve:
	uv run uvicorn wcag_assistant.api.main:app --reload --port 8000
