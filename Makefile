.DEFAULT_GOAL := help
.PHONY: help install install-all lint format test ingest index eval eval-chunking eval-gate chat cost serve deploy-build deploy-up deploy-down

help:
	@echo "install      Install core runtime + dev dependencies"
	@echo "install-all  Install core + dev + all extras (llm, retrieval)"
	@echo "lint         Run ruff lint checks"
	@echo "format       Run ruff formatter"
	@echo "test         Run the test suite"
	@echo "ingest       Build the corpus from W3C sources (M1)"
	@echo "index        Build the LanceDB + BM25 index (M2)"
	@echo "eval         Run the retrieval/answer evaluation harness (M5)"
	@echo "eval-chunking Run chunking ablations C0-C3 (M5)"
	@echo "eval-gate    Fail if retrieval hit@5 regressed (M5)"
	@echo "chat         Terminal chat over the built index (M4)"
	@echo "cost         Aggregate chat_final JSON logs (M8)"
	@echo "serve        Run the FastAPI app with autoreload (M6)"
	@echo "deploy-build Build the production image (M9)"
	@echo "deploy-up    Start app + Caddy from docker-compose.prod.yml (M9)"
	@echo "deploy-down  Stop the production stack (M9)"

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

eval-chunking:
	uv run python -m evals.run_chunking

eval-gate:
	uv run python -m evals.gate

chat:
	uv run python -m wcag_assistant.generation

cost:
	uv run python -m wcag_assistant.cost_report

serve:
	uv run uvicorn wcag_assistant.api.main:app --reload --port 8000

deploy-build:
	docker compose -f docker-compose.prod.yml build

deploy-up:
	docker compose -f docker-compose.prod.yml up -d

deploy-down:
	docker compose -f docker-compose.prod.yml down
