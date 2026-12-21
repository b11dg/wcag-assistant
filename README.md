# WCAG/ARIA Assistant

Многоязычный ассистент по доступности для разработчиков. Отвечает на вопросы о
WCAG 2.2 на **русском**, **украинском (UA)** или **английском** языке, опирается
только на официальные материалы W3C и цитирует конкретные критерии успеха со
ссылками. Если в источниках ответа нет — честно сообщает об этом.

> Статус: этапы **M0–M8** (каркас, ингест, индексация, гибридный поиск,
> генерация с цитатами, eval-харнесс, SSE API, доступный веб-чат,
> наблюдаемость и стоимость) и **M9**: многостадийный Docker образ,
> `docker compose`, CI-сборка и **деплой на Modal**. Демо:
> <https://nickybondarinno--wcag-assistant-api.modal.run>. Осталась
> README-полировка (M10).

## Языки

- Интерфейс и ответы: `ru`, `ua`, `en` (английский — также язык корпуса W3C).
- `ua` — внутренний код локали для украинского; в атрибуте HTML `lang`
  используется стандартный BCP-47-тег `uk`.
- Язык ответа определяется языком вопроса.
- Набор локалей задаётся через `SUPPORTED_LOCALES`, локаль по умолчанию — через
  `DEFAULT_LOCALE` (defaults to `ua`, Ukrainian).

## Что умеет (объём v1)

- Ответы по критериям успеха WCAG 2.2 и документам Understanding.
- Гибридный поиск (векторы + BM25), слияние RRF и реранкинг.
- Цитаты, проверяемые кодом по найденным фрагментам.
- Потоковый API (SSE) и доступный веб-интерфейс: лендинг, чат и аудит HTML.
- Аудит статического HTML: axe-core в изолированном офлайн-браузере + объяснения
  со ссылками на WCAG 2.2 (React-компоненты пока не поддерживаются).
- Только по теме WCAG: произвольные запросы и попытки prompt injection отклоняются;
  жёсткие лимиты входа/выхода и rate limit.

## Стек

Python 3.12, pydantic v2, FastAPI, LanceDB, fastembed, Flashrank, Playwright +
axe-core, LangGraph, React + TypeScript + Vite + Mantine. Тяжёлые ML-зависимости вынесены в опциональные extras
(`llm`, `retrieval`).

## Быстрый старт

```bash
# core runtime + dev tools
make install

# линтер и тесты
make lint
make test
```

Полный набор зависимостей (включая ML/retrieval) и сборка индекса:

```bash
make install-all
make ingest   # корпус W3C -> data/processed/chunks.jsonl
make index    # эмбеддинги -> data/index/lancedb + data/index/bm25_tokens.json

# проверка гибридного поиска на одном вопросе
uv run python -m wcag_assistant.retrieval.pipeline "What is the minimum target size?"

# CLI-чат с цитатами (нужны LLM_MODEL и LLM_API_KEY)
make chat

# evals: A–E retrieval, отчёт в evals/REPORT.md; чанкинг-абляции; CI-гейт
make eval
make eval-chunking
make eval-gate

# API с SSE (нужны LLM_MODEL и LLM_API_KEY)
make serve
curl -N -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the minimum target size?"}'
```

Эндпоинты: `POST /api/chat` (SSE `retrieval`/`token`/`final`/`error`),
`GET /api/health`, `GET /api/sc/{sc_id}`. CORS — `CORS_ORIGINS`, лимиты —
`RATE_LIMIT_PER_MINUTE`, `MAX_BODY_BYTES`, `MAX_OUTPUT_TOKENS`.

Фронтенд (Vite + React + TypeScript):

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173, /api проксируется на :8000
npm run lint
npm test
npm run test:e2e   # Playwright + axe, нужен Chromium
```

Доступность: [`docs/ACCESSIBILITY.md`](docs/ACCESSIBILITY.md), демо —
[`docs/demo.gif`](docs/demo.gif).

Наблюдаемость и стоимость (M8):

```bash
# опционально: Langfuse-трейсинг, если заданы LANGFUSE_PUBLIC_KEY/SECRET_KEY
# спаны: retrieve -> rerank и generate (модель, язык, версия промпта, токены, latency)

# агрегат по JSON-логам: p50/p95 latency, доля отказов, токены, стоимость на 1000 вопросов
make serve 2>&1 | tee /tmp/wcag.log
make cost < /tmp/wcag.log
```

Схема спанов: [`docs/langfuse-trace.svg`](docs/langfuse-trace.svg). Реальный
скриншот трейса пока не приложен: для него нужны ключи Langfuse.

Docker (M9):

```bash
cp .env.example .env    # укажите LLM_API_KEY и LLM_MODEL
docker compose up --build
# API + собранный интерфейс: http://localhost:8000
docker compose down
```

Образ многостадийный: Node собирает SPA, Python-стадия ставит зафиксированные
зависимости (`uv.lock`), собирает индекс из закоммиченного снимка W3C и
предзагружает модели эмбеддингов и реранкера. Контейнер работает от non-root и
имеет `HEALTHCHECK` на `/api/health`; секреты берутся из `.env` во время запуска
и не попадают в образ.

Демо развёрнуто на Modal (бесплатные кредиты, scale-to-zero):
<https://nickybondarinno--wcag-assistant-api.modal.run> —
[`docs/DEPLOY_MODAL.md`](docs/DEPLOY_MODAL.md). После пуша в `main` GitHub
Actions прогоняет Python/frontend/Docker-проверки и при успехе автоматически
передеплоит приложение на Modal. Готовые варианты для других
хостов: [`docs/DEPLOY_RENDER.md`](docs/DEPLOY_RENDER.md) (`render.yaml`, нужен
тариф 2 GB) и [`docs/DEPLOY_ORACLE.md`](docs/DEPLOY_ORACLE.md) (ARM64, Caddy +
HTTPS). Зависимости также экспортированы в `requirements.txt`; канонический
lock-файл — `uv.lock`.

На Intel macOS с macOS < 13 пин `onnxruntime` автоматически понижается до
`1.19.2` (у `1.23.2` нет wheels для `macosx_12_0_x86_64`); на остальных
платформах используется `1.23.2`. Если установка всё же невозможна — используйте
Docker.

## Корпус

- Снимок WCAG 2.2: `2026-12-02`; 86 критериев успеха; 783 чанка
  (89 нормативных, 694 Understanding).
- Индекс: LanceDB `data/index/lancedb`, 783 вектора по 384 измерения
  (`intfloat/multilingual-e5-small`), около 1.8 MB; токены BM25 —
  `data/index/bm25_tokens.json`.
- Источники, commit W3C и лицензия: [`data/raw/SOURCES.md`](data/raw/SOURCES.md),
  [`NOTICE.md`](NOTICE.md).

## Структура

```
src/wcag_assistant/   пакет приложения (config, schemas, ingest, index, retrieval,
                      generation, api, i18n)
tests/                автотесты
evals/                golden-набор и eval-харнесс
frontend/             React + TypeScript интерфейс
data/raw/             датированные снимки источников W3C
data/processed/       производные артефакты (в .gitignore)
docs/                 архитектура и доступность
```

## Документация W3C и лицензия

Проект использует материалы W3C (WCAG 2.2 и Understanding). Атрибуция и условия
описаны в [`NOTICE.md`](NOTICE.md). Код проекта распространяется по лицензии MIT
([`LICENSE`](LICENSE)).

---

# English

A multilingual (RU/UA/EN) accessibility assistant for developers. It answers
WCAG 2.2 questions in the language of the question, grounds every answer in
official W3C material, and cites the exact success criteria. If the sources do
not contain the answer, it says so. **Status: M0–M8 (scaffold, corpus ingestion,
indexing, hybrid retrieval, grounded answers, eval harness, SSE API, accessible
web chat, observability and cost) plus M9 (multi-stage Docker image,
`docker compose`, CI image build and the Modal deployment). Live demo:
<https://nickybondarinno--wcag-assistant-api.modal.run>. The M10 README polish
remains.**

## Languages

- UI and answers: `ru`, `ua`, `en` (English is also the language of the W3C corpus).
- `ua` is the project's internal locale key for Ukrainian; the HTML `lang`
  attribute uses the standard BCP-47 tag `uk`.
- The answer language follows the question language.
- Supported locales are configured via `SUPPORTED_LOCALES`, the default via
  `DEFAULT_LOCALE` (defaults to `ua`, Ukrainian).

## Scope (v1)

- Answers based on WCAG 2.2 success criteria and Understanding documents.
- Hybrid retrieval (vectors + BM25), RRF fusion and reranking.
- Code-validated citations against retrieved chunks.
- Streaming API (SSE) and an accessible web UI: landing, chat and HTML audit.
- Static HTML audit: axe-core in an offline headless browser plus grounded
  explanations (React components are not supported yet).
- WCAG-only scope: arbitrary requests and prompt-injection attempts are refused;
  strict input/output limits and rate limiting.

## Stack

Python 3.12, pydantic v2, FastAPI, LanceDB, fastembed, Flashrank, Playwright +
axe-core, LangGraph, React + TypeScript + Vite + Mantine. Heavy ML dependencies live in optional extras (`llm`,
`retrieval`).

## Quick start

```bash
make install
make lint
make test
```

Full dependency set (including ML/retrieval) and index build:

```bash
make install-all
make ingest   # W3C corpus -> data/processed/chunks.jsonl
make index    # embeddings -> data/index/lancedb + data/index/bm25_tokens.json

# sanity-check hybrid retrieval on one question
uv run python -m wcag_assistant.retrieval.pipeline "What is the minimum target size?"

# cited CLI chat (requires LLM_MODEL and LLM_API_KEY)
make chat

# evals: retrieval configs A–E -> evals/REPORT.md; chunking ablations; CI gate
make eval
make eval-chunking
make eval-gate

# SSE API (requires LLM_MODEL and LLM_API_KEY)
make serve
curl -N -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the minimum target size?"}'
```

Endpoints: `POST /api/chat` (SSE `retrieval`/`token`/`final`/`error`),
`GET /api/health`, `GET /api/sc/{sc_id}`. CORS via `CORS_ORIGINS`; limits via
`RATE_LIMIT_PER_MINUTE`, `MAX_BODY_BYTES`, `MAX_OUTPUT_TOKENS`.

Frontend (Vite + React + TypeScript):

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173, /api proxied to :8000
npm run lint
npm test
npm run test:e2e   # Playwright + axe, Chromium required
```

Accessibility: [`docs/ACCESSIBILITY.md`](docs/ACCESSIBILITY.md); demo:
[`docs/demo.gif`](docs/demo.gif).

Observability and cost (M8):

```bash
# optional Langfuse tracing when LANGFUSE_PUBLIC_KEY/SECRET_KEY are set
# spans: retrieve -> rerank and generate (model, language, prompt version, usage, latency)

# JSON-log aggregate: p50/p95 latency, refusal rate, tokens, cost per 1000 answers
make serve 2>&1 | tee /tmp/wcag.log
make cost < /tmp/wcag.log
```

Span schematic: [`docs/langfuse-trace.svg`](docs/langfuse-trace.svg). A real
trace screenshot is still missing because it needs Langfuse keys.

Docker (M9):

```bash
cp .env.example .env    # set LLM_API_KEY and LLM_MODEL
docker compose up --build
# API + built UI: http://localhost:8000
docker compose down
```

The image is multi-stage: Node builds the SPA, a Python stage installs locked
dependencies (`uv.lock`), builds the index from the committed W3C snapshot, and
pre-downloads the embedding and rerank models. The runtime is non-root, exposes a
`HEALTHCHECK` on `/api/health`, and reads secrets from `.env` at run time (they
are never baked into the image).

The demo is deployed on Modal (free credits, scale-to-zero):
<https://nickybondarinno--wcag-assistant-api.modal.run> —
[`docs/DEPLOY_MODAL.md`](docs/DEPLOY_MODAL.md). On pushes to `main`, GitHub
Actions runs the Python, frontend and Docker checks and redeploys to Modal when
they are green. Alternative host runbooks:
[`docs/DEPLOY_RENDER.md`](docs/DEPLOY_RENDER.md) (`render.yaml`, 2 GB plan
required) and [`docs/DEPLOY_ORACLE.md`](docs/DEPLOY_ORACLE.md) (ARM64, Caddy +
HTTPS). Dependencies are also exported to `requirements.txt`; `uv.lock` remains
the canonical lockfile.

On Intel macOS before macOS 13 the `onnxruntime` pin falls back to `1.19.2`
(`1.23.2` has no `macosx_12_0_x86_64` wheel); other platforms use `1.23.2`. If
installation is still impossible, use Docker.

## Corpus

- WCAG 2.2 snapshot: `2026-12-02`; 86 success criteria; 783 chunks
  (89 normative, 694 Understanding).
- Index: LanceDB `data/index/lancedb`, 783 vectors of 384 dimensions
  (`intfloat/multilingual-e5-small`), about 1.8 MB; BM25 tokens in
  `data/index/bm25_tokens.json`.
- Sources, W3C commit and license: [`data/raw/SOURCES.md`](data/raw/SOURCES.md),
  [`NOTICE.md`](NOTICE.md).

## Layout

```
src/wcag_assistant/   application package (config, schemas, ingest, index,
                      retrieval, generation, api, i18n)
tests/                automated tests
evals/                golden set and evaluation harness
frontend/             React + TypeScript UI
data/raw/             dated snapshots of W3C sources
data/processed/       derived artifacts (gitignored)
docs/                 architecture and accessibility
```

## W3C material and license

This project uses W3C material (WCAG 2.2 and Understanding). Attribution and terms
are in [`NOTICE.md`](NOTICE.md). The project code is MIT licensed
([`LICENSE`](LICENSE)).
