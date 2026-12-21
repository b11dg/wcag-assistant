# Handoff: current project state

This file is the starting point for a new session. Read it together with
`README.md` and `PLAN.md` (local, gitignored).

## Where we are

- **Done:** M0–M8 — scaffold, W3C ingestion, index, hybrid retrieval, grounded
  generation, eval harness, SSE API, accessible frontend, optional Langfuse
  tracing and cost report. M9 packaging: multi-stage `Dockerfile` (Node build,
  locked `uv` deps, in-image index build, pre-warmed model caches), static SPA
  serving, non-root runtime with `HEALTHCHECK`, `docker-compose.yml`, and a CI
  PR job that builds the image without pushing. **M9 deploy is done on Modal**
  (workspace `nickybondarinno`, scale-to-zero) — live demo:
  <https://nickybondarinno--wcag-assistant-api.modal.run>; runbook:
  `docs/DEPLOY_MODAL.md`. Alternatives are prepared: `render.yaml` +
  `docs/DEPLOY_RENDER.md` (2 GB Standard plan) and Oracle Cloud:
  `docker-compose.prod.yml`, `deploy/Caddyfile`, systemd unit,
  `docs/DEPLOY_ORACLE.md`.
- **Next:** M10 README polish (and optionally an Oracle/Render deploy). Do not
  start until the user asks.
- Current branch: `main`. Check `git log --oneline -10` for the latest commits.

## Repository layout

- `src/wcag_assistant/` — Python package:
  - `ingest/`, `index/`, `retrieval/`, `generation/`, `api/`, `i18n/`
  - `tracing.py` — optional Langfuse (`NullTracer` without keys)
  - `cost_report.py` — `make cost`
- `frontend/` — Vite + React 19 + TypeScript UI. Light-only design system based
  on Mantine 9, Manrope/Inter fonts and Tabler icons: landing at `/`, chat at
  `/chat`. Playwright + axe e2e tests.
- `evals/` — 42-question draft golden set, harness, bilingual `REPORT.md`,
  `ANALYSIS.md`, chunking ablations, CI baseline/gate.
- `docs/` — `ACCESSIBILITY.md`, `OVERVIEW.md`, deploy runbooks, `assets/`
  (screenshots, GIF demos, social preview), `langfuse-trace.svg`, this handoff.
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `requirements.txt` — M9
  packaging (`requirements.txt` is a `uv export --all-extras` mirror; `uv.lock`
  is canonical).
- `render.yaml`, `docs/DEPLOY_RENDER.md` — Render blueprint (2 GB plan).
- `deploy/modal_app.py`, `docs/DEPLOY_MODAL.md` — live Modal deployment.
- `docker-compose.prod.yml`, `deploy/`, `docs/DEPLOY_ORACLE.md` — production
  stack (Caddy TLS, systemd) for Oracle Cloud.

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

Docker:

```bash
cp .env.example .env    # fill LLM_API_KEY and LLM_MODEL
docker compose up --build
# http://localhost:8000 serves the API and the built SPA
```

The image rebuilds the index from the committed `data/raw` snapshot and warms
`/app/models/{fastembed,flashrank}`, so no local `data/index` or model download is
needed at run time. `.env` is read at run time and is not copied into the image.

Production stack (Oracle VM; Caddy handles HTTPS; set `DOMAIN` in `.env`):

```bash
make deploy-build
make deploy-up
```

See `docs/DEPLOY_ORACLE.md` for the full runbook.

Modal deploy (already authenticated; injects `.env` as a Modal Secret):

```bash
modal deploy deploy/modal_app.py
```

Live URL: <https://nickybondarinno--wcag-assistant-api.modal.run>. Render
blueprint (`render.yaml`) is available via `docs/DEPLOY_RENDER.md`.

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
MAX_OUTPUT_TOKENS=4000
LANGFUSE_HOST=https://cloud.langfuse.com
LANGFUSE_PUBLIC_KEY=...
LANGFUSE_SECRET_KEY=...
```

Notes:
- `.env` only needs overrides and secrets. Every key in `.env.example` has a
  matching default in `src/wcag_assistant/config.py`, so copying the whole example
  is optional and risks drift; unknown keys are ignored (`extra="ignore"`).
- `LANGFUSE_BASE_URL` is the Langfuse SDK's preferred variable, while this app
  reads `LANGFUSE_HOST` and passes it explicitly. Both are set to the same cloud
  URL now; keep `LANGFUSE_HOST` or teach `Settings` the alias if the SDK wins out.
- The free model is rate-limited upstream sometimes; the client retries 3 times.
  Switch `LLM_MODEL` to another free model or use credits/BYOK if it persists.
- Reasoning models need a larger `MAX_OUTPUT_TOKENS`; 4000 is the current value.
  1500 caused RU answers to hit the cap with no citation, which the app treated
  as a refusal.
- Langfuse keys are optional. Without them `NullTracer` is used and nothing is
  sent anywhere.
- Ollama is **not** used now; it was only a local smoke-test fallback.
- Never print or commit `.env` secrets.

## Status and verification

- Python: **143 tests** pass; ruff/format clean.
- Frontend: **21 Vitest/jest-axe** tests, **5 Playwright + axe** tests; lint and
  build pass. Playwright 1.52 + Chromium is installed for Python audit tests
  (pinned for macOS 12 compatibility); Docker/CI install Chromium as well. The UI was redesigned (light Mantine theme, landing `/` + chat
  `/chat`, full-page scrolling with sticky composer); FastAPI serves `/chat` for
  deep links.
- Docker: image built and smoke-tested locally with the legacy builder (no buildx
  on this machine; `docker/setup-buildx-action` handles CI). In-container checks:
  `index_loaded:true`, SPA at `/`, `/api/sc/2.5.8`, structured JSON 404, and no
  model downloads at startup (fastembed + Flashrank caches baked into the image).
- CI: Python job (offline corpus → index → retrieval gate → pytest), frontend
  job (lint/test/axe e2e/build) and Docker job (image build + `/api/health`
  smoke test) run on pushes and PRs. On a push to `main`, after all three pass,
  the `deploy-modal` job runs `modal deploy` using the `wcag-assistant-env`
  Modal Secret and the `MODAL_TOKEN_ID`/`MODAL_TOKEN_SECRET` GitHub secrets.
  Update the Modal Secret after changing `.env`:
  `modal secret create wcag-assistant-env --from-dotenv .env --force`.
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
- Default UI/API locale is Ukrainian (`ua`); the frontend no longer
  auto-detects the browser language on first visit.
- Presentation package: README was rewritten as a reviewer-facing landing
  (badges, live demo, screenshots, GIF demos, "try in 60 seconds", Mermaid
  architecture, evals/tests table, limitations); added `docs/OVERVIEW.md`
  (RU/EN one-pager) and `docs/assets/` (`landing.png`, `chat.png`, `audit.png`,
  `demo-chat.gif`, `demo-audit.gif`, `social-preview.png`, `logo.svg`).
  Updated `frontend/scripts/demo.mjs` to regenerate the two GIFs. GitHub repo
  description/homepage/topics are set; social preview image still needs a manual
  upload in GitHub Settings.
- Motion: landing sections reveal on scroll (IntersectionObserver), hero
  preview floats gently, chat messages and audit cards fade in, the audit form
  shows typing dots + shimmer skeleton cards while waiting and a spinner in the
  submit button. All motion is disabled under `prefers-reduced-motion`.
- Frontend now has a landing page (`/`), chat (`/chat`) and HTML audit
  (`/audit`). The chat uses document-level scrolling with an in-flow composer
  (not sticky, so it never covers messages), refusal answers hide sources, the
  language switcher is an iconless select with an accessible name, and all
  clickable elements show a pointer cursor. Theme is light-only (dark mode was
  intentionally removed). Manual keyboard/VoiceOver passes remain pending.
- HTML audit v1 is implemented: `POST /api/audit`, LangGraph nodes
  (`parse_input → run_axe → retrieve_criteria → explain_and_fix →
  validate_citations`), offline Chromium + axe-core, grounded JSON explanations
  with citation validation. Full documents keep their missing `lang`/`<title>`
  so axe reports them; bare `<a>` without `href` is reported by the custom
  `anchor-without-href` rule mapped to 4.1.2. React/TSX input is not supported
  yet; the 10–15 snippet audit eval set from the phase-2 plan is still to be
  added.
- Dialog/chat retrieval still uses hybrid config C/D in production even though
  eval config A (vector-only) scored best; query translation is still not wired
  into the serving path. This is why a literal `alt=""` question can retrieve
  unrelated chunks and end in a refusal.
- M8 added a span schematic, not a real Langfuse screenshot.
- M9 deploy is **done on Modal** (free credits, scale-to-zero): health, SPA,
  `/api/sc/2.5.8`, RU/UA chat and an off-topic refusal were verified on
  2026-12-20. Oracle is still not deployed (no VM), and Render is not deployed
  (its 512 MB Free/Starter tiers cannot hold the image). The CI image-build job
  runs only on `pull_request` and never pushes.
- Measured image footprint: ~1.04 GiB working set idle, ~21 s startup on an
  emulated VM. This rules out 512 MB/1 GB free tiers; Modal uses 2 GB, Render
  needs the 2 GB Standard plan, Oracle uses the 2 OCPU / 4 GB A1 shape.
- The Docker build downloads the embedding/rerank models and embeds the index, so
  the first CI build is slow; the buildx GHA cache (`type=gha`) mitigates reruns.

## New-session checklist

1. Read this file, `README.md`, and `PLAN.md`.
2. Check `git status`, `git log --oneline -10`, and CI status.
3. Confirm `.env` exists and never print its secrets.
4. Run `uv run pytest` and (optionally) frontend tests before changing code.
5. Start the next milestone only after the user asks.
6. After finishing a milestone: do **not** commit or push; wait for the user to
   say "commit and push".
