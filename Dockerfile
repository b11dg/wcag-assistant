# syntax=docker/dockerfile:1

# --- Stage 1: build the React frontend -------------------------------------
FROM node:22-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Stage 2: install Python deps, build the index, warm model caches ------
FROM python:3.12-slim-bookworm AS python-builder
COPY --from=ghcr.io/astral-sh/uv:0.12.19 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    FASTEMBED_CACHE_PATH=/app/models/fastembed \
    FLASHRANK_CACHE_DIR=/app/models/flashrank

WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN uv sync --frozen --no-dev --all-extras

# Build the corpus from the committed W3C snapshot (no network fetch), then the
# LanceDB + BM25 index. This also downloads the embedding model into
# FASTEMBED_CACHE_PATH, which the runtime stage copies as-is.
COPY data/raw ./data/raw
RUN /app/.venv/bin/python -m wcag_assistant.ingest --no-fetch \
    && /app/.venv/bin/python -m wcag_assistant.index.build

# Pre-download the Flashrank cross-encoder so the container never fetches it at
# cold start. The model name comes from the same Settings/defaults as runtime.
# Keep this a single line: the legacy builder does not support heredocs.
RUN /app/.venv/bin/python -c "from flashrank import Ranker; from wcag_assistant.config import Settings; Ranker(model_name=Settings().rerank_model, cache_dir='/app/models/flashrank')" \
    && test -n "$(ls -A /app/models/flashrank)"

# --- Stage 3: minimal runtime ----------------------------------------------
FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:${PATH}" \
    PORT=8000 \
    FASTEMBED_CACHE_PATH=/app/models/fastembed \
    FLASHRANK_CACHE_DIR=/app/models/flashrank \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

RUN groupadd --system app && useradd --system --gid app --home /app app

WORKDIR /app
# Code and the virtualenv stay root-owned and read-only for the app user; only
# the index/corpus and pre-warmed model caches are owned by ``app`` in case a
# library wants to touch its cache. Root-owned sources also means a compromised
# process cannot rewrite the application.
COPY --from=python-builder /app/.venv /app/.venv
COPY --from=python-builder /app/src /app/src
COPY --from=python-builder --chown=app:app /app/data /app/data
COPY --from=python-builder --chown=app:app /app/models /app/models
COPY --from=frontend /app/frontend/dist /app/frontend/dist
COPY pyproject.toml README.md LICENSE ./

# Static HTML audit renders snippets in headless Chromium offline. Install the
# browser and its system libraries at build time; runtime has no network.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        fonts-liberation \
        libasound2 \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libcairo2 \
        libcups2 \
        libdbus-1-3 \
        libdrm2 \
        libgbm1 \
        libglib2.0-0 \
        libnspr4 \
        libnss3 \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libx11-6 \
        libx11-xcb1 \
        libxcb1 \
        libxcomposite1 \
        libxdamage1 \
        libxext6 \
        libxfixes3 \
        libxkbcommon0 \
        libxrandr2 \
    && rm -rf /var/lib/apt/lists/* \
    && /app/.venv/bin/playwright install chromium \
    && chmod -R a+rX /ms-playwright

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, sys, urllib.request; port = os.environ.get('PORT', '8000'); sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=4).status == 200 else 1)"

CMD ["sh", "-c", "exec uvicorn wcag_assistant.api.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --proxy-headers --forwarded-allow-ips=*"]
