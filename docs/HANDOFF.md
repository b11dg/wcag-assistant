# Handoff: current project state

This file is the starting point for a new session. Read it together with
`README.md` and `PLAN.md` (local, gitignored).

## Where we are

- **Done:** M0–M8 — scaffold, W3C ingestion, index, hybrid retrieval, grounded
  generation, eval harness, SSE API, accessible frontend, optional Langfuse
  tracing and cost report.
- **Next:** M9 — Docker, prebuilt index and models, static frontend serving,
  healthcheck, deploy. Do not start it until the user asks.
- Current branch: `main`. Check `git log --oneline -10` for the latest commits.

## Repository layout

- `src/wcag_assistant/` — Python package:
  - `ingest/`, `index/`, `retrieval/`, `generation/`, `api/`, `i18n/`
  - `tracing.py` — optional Langfuse (`NullTracer` without keys)
  - `cost_report.py` — `make cost`
- `frontend/` — Vite + React + TypeScript chat UI and Playwright tests.
- `evals/` — 42-question draft golden set, harness, bilingual `REPORT.md`,
  `ANALYSIS.md`, chunking ablations, CI baseline/gate.
- `docs/` — `ACCESSIBILITY.md`, `demo.gif`, `langfuse-trace.svg`, this handoff.
- `PLAN.md` — detailed milestone plan; **not committed** (personal notes).
- `data/raw/` — committed W3C snapshots; `data/processed/` and `data/index/`
  are generated and ignored.

## How to run

Python:

```bash
make install-all
make ingest          # uses W3C snapshots (or --no-fetch via python -m ...)
make index
make serve           # API on :8000
uv run pytest
```

Frontend:

```bash
cd frontend
npm install
npm run dev          # :5173, proxies /api to :8000
npm run lint
npm test
npm run test:e2e
npm run build
```

Useful:

- `make chat` — terminal chat.
- `make eval` — retrieval/answer evals; `make eval-gate` — CI gate.
- `make cost < /tmp/wcag.log` — latency/token/cost summary.
- API docs: http://127.0.0.1:8000/docs.

## Local `.env` (ignored, never commit)

The current local development setup points at **OpenRouter**, not Ollama:

```env
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=nvidia/nemotron-3.5-lightning:free
MAX_OUTPUT_TOKENS=1500
LANGFUSE_HOST=https://cloud.langfuse.com
LANGFUSE_PUBLIC_KEY=...
LANGFUSE_SECRET_KEY=...
```

Notes:
- The free model is rate-limited upstream sometimes; the client retries 3 times.
  Switch `LLM_MODEL` to another free model or use credits/BYOK if it persists.
- Reasoning models need a larger `MAX_OUTPUT_TOKENS`; 1500 is the current value.
- Langfuse keys are optional. Without them `NullTracer` is used and nothing is
  sent anywhere.
- Ollama is **not** used now; it was only a local smoke-test fallback.
- Never print or commit `.env` secrets.

## Status and verification

- Python: **132 tests** pass; ruff/format clean.
- Frontend: **16 Vitest/jest-axe** tests, **3 Playwright + axe** tests; lint and
  build pass.
- CI: Python job (offline corpus → index → retrieval gate → pytest) and frontend
  job (lint/test/axe e2e/build) are configured and were green before M8.
- Langfuse: `LangfuseTracer` initializes when keys are present; spans
  `retrieve → rerank` and `generate` carry usage/latency/refused. A real trace
  screenshot is still missing because it needs a Langfuse account.

## Known gaps / decisions

- Golden labels are a **draft**; 0/42 have been human-reviewed.
- VoiceOver manual pass is **not done**; see `docs/ACCESSIBILITY.md`.
- Query translation for BM25 exists as an injected callable and is used by eval
  config E, but is **not wired into the production pipeline** yet.
- Reranking is skipped for untranslated RU/UA queries (English cross-encoder).
- `REFUSE_BELOW_SCORE=0`; retrieval-only refusal is not calibrated.
- Retrieval config A (vector only) is currently the best on the draft set;
  hybrid RRF and rerank are kept as configurable ablations. C1 overlap is
  promising but not adopted until labels are verified.
- Rate limit is in-memory per process; body limit checks `Content-Length`;
  retrieval is synchronous inside the async endpoint.
- Frontend v1 has a fixed chat layout; landing page + separate chat page and the
  double-scroll UX rework are deferred to v2.
- M8 added a span schematic, not a real Langfuse screenshot.

## New-session checklist

1. Read this file, `README.md`, and `PLAN.md`.
2. Check `git status`, `git log --oneline -10`, and CI status.
3. Confirm `.env` exists and never print its secrets.
4. Run `uv run pytest` and (optionally) frontend tests before changing code.
5. Start the next milestone only after the user asks.
6. After finishing a milestone: do **not** commit or push; wait for the user to
   say "commit and push".
