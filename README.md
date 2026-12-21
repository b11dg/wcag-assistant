<p align="center">
  <img src="docs/assets/logo.svg" alt="" width="76" height="76">
</p>

<h1 align="center">WCAG Assistant</h1>

<p align="center">
  <strong>Многоязычный ассистент по WCAG 2.2 с проверяемыми цитатами и аудитом HTML</strong>
</p>

<p align="center">
  <a href="https://nickybondarinno--wcag-assistant-api.us-east.modal.run/"><img src="https://img.shields.io/badge/Live%20Demo-Modal-4338ca?style=for-the-badge" alt="Live Demo"></a>
  <a href="https://github.com/b11dg/wcag-assistant/actions/workflows/ci.yml"><img src="https://github.com/b11dg/wcag-assistant/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license">
  <img src="https://img.shields.io/badge/Python-3.12-blue" alt="Python 3.12">
  <img src="https://img.shields.io/badge/React-19%20%2B%20Mantine-4338ca" alt="React 19 + Mantine">
</p>

<p align="center">
  <a href="#по-русски">Русский</a> · <a href="#english">English</a> · <a href="docs/OVERVIEW.md">Краткий обзор / Overview</a>
</p>

**Live demo:** <https://nickybondarinno--wcag-assistant-api.us-east.modal.run/> — лендинг, `/chat` и `/audit`.  
Бесплатный хостинг (Modal, scale-to-zero): первый запрос после сна занимает ~15–20 с, аудит с бесплатной LLM — до минуты.

![Лендинг WCAG Assistant](docs/assets/landing.png)

| Чат с цитатами | Аудит HTML |
| --- | --- |
| ![Чат](docs/assets/chat.png) | ![Аудит](docs/assets/audit.png) |

<details>
<summary><strong>GIF-демо: чат и HTML-аудит</strong></summary>

![Демо чата](docs/assets/demo-chat.gif)

![Демо аудита](docs/assets/demo-audit.gif)

</details>

## По-русски

### Что это

Многоязычный (RU / UA / EN) ассистент по доступности WCAG 2.2 для разработчиков.
Отвечает только по официальному корпусу W3C, цитирует конкретные критерии успеха
и проверяет каждую цитату кодом. Если в источниках ответа нет — честно сообщает
об этом. Второй режим — **аудит статического HTML**: находит нарушения axe-core
в изолированном офлайн-браузере и объясняет их со ссылками на WCAG.

### Попробовать за 60 секунд

1. Открыть <https://nickybondarinno--wcag-assistant-api.us-east.modal.run/>.
2. Перейти в `/chat`, кликнуть пример вопроса и получить ответ с `[1]` и
   карточками источников; открыть ссылку на W3C.
3. Задать вопрос вне темы («Як приготувати борщ?») — ассистент откажет и не
   покажет список источников.
4. Открыть `/audit` → «Вставити приклад» → «Перевірити HTML» — получить
   нарушения с объяснением и исправлением.
5. Вставить `<html><body><a>Placeholder</a></body></html>` — увидеть
   `document-title` (2.4.2), `html-has-lang` (3.1.1) и `anchor-without-href`
   (4.1.2).
6. Заглянуть в GitHub Actions и [`evals/REPORT.md`](evals/REPORT.md).

### Зачем это нужно

LLM уверенно называют номера критериев и формулировки, но могут ошибаться, а
обычный чат не показывает, откуда взят ответ. Проект закрывает это:

- **Grounding:** ответы строятся по снимку WCAG 2.2 + Understanding (86
  критериев, 783 чанка), а не по памяти модели.
- **Проверка цитат:** ответ без валидной ссылки `[n]` не принимается — один
  retry и отказ; ссылки ведут на `w3.org`.
- **Честный отказ:** вне темы или без опоры — отказ, источники скрываются.
- **Аудит HTML:** санитайз сниппета, офлайн Chromium + axe-core, объяснения и
  исправления с цитатами. React/TSX пока не поддерживается — нужен
  sandbox-рендерер.

### Возможности

- Чат с SSE-стримингом, карточками источников и кликабельными цитатами (`/chat`).
- Три языка; украинский — язык интерфейса по умолчанию; ответ на языке вопроса.
- Аудит HTML (`/audit`): `html-has-lang`, `document-title`, `image-alt`,
  `color-contrast`, `button-name`, custom `anchor-without-href` и другие правила
  axe-core WCAG A/AA.
- Доступный интерфейс: светлая Mantine-тема, skip-link, live-regions,
  клавиатура, 320px/200%, `prefers-reduced-motion`, axe e2e-тесты.
- Prompt-injection guard и защита от утечки системного промпта, лимиты
  входа/выхода, rate limit, офлайн-браузер без сети и пользовательских скриптов.
- Pydantic-валидация запросов и событий, структурированный JSON-ответ аудита,
  версии промптов в логах, OpenRouter-совместимый async-клиент LLM с retry.
- Наблюдаемость: JSON-логи, опциональный Langfuse-трейсинг, отчёт по стоимости
  и задержкам (`make cost`).
- CI/CD: GitHub Actions → тесты, сборка Docker → автодеплой на Modal после
  зелёного `main`.

### Как это работает

**Чат:**

```mermaid
flowchart LR
  Q[Вопрос RU / UA / EN] --> R[Retrieval: e5 + BM25 + RRF + rerank]
  W[WCAG 2.2 snapshot] --> I[783 чанка → LanceDB + BM25 index]
  I --> R
  R --> C[Контекст с нумерованными источниками]
  C --> L[LLM]
  L --> V[Валидация цитат / retry / отказ]
  V --> U[SSE → React UI]
```

**Аудит HTML:**

```mermaid
flowchart LR
  H[Статический HTML] --> S[Sanitize: без script и on*]
  S --> A[Chromium offline + axe-core]
  A --> G[LangGraph: parse → axe → retrieve → explain → validate]
  G --> O[Нарушения + объяснения + источники]
```

Архитектурные детали: [`docs/PROJECT_STRUCTURE.md`](docs/PROJECT_STRUCTURE.md),
[`docs/HANDOFF.md`](docs/HANDOFF.md).

### Качество и проверки

| Проверка | Результат |
| --- | --- |
| Python-тесты | **143** (pytest), ruff/format clean |
| Frontend | **21** Vitest/jest-axe, **5** Playwright + axe e2e; eslint/build clean |
| Retrieval evals | vector-only (A) hit@5 **0.800**; BM25-only 0.400; hybrid RRF 0.733; hybrid+rerank 0.767 |
| CI/CD | lint/test/frontend/docker на push и PR; автодеплой на Modal после зелёного `main` |
| Деплой | Modal Starter: $30/мес бесплатных кредитов, без карты |

Evals и ограничения честно описаны в [`evals/REPORT.md`](evals/REPORT.md):
golden-набор ещё черновик, answer-eval впереди; production пока использует
гибридный retrieval, хотя vector-only показал лучший hit@5.

### Стек

Python 3.12, pydantic v2, FastAPI, LanceDB, fastembed, Flashrank, Playwright +
axe-core, LangGraph, React 19 + TypeScript + Vite + Mantine, Docker, Modal,
GitHub Actions.

### Быстрый старт

```bash
# зависимости (включая ML/retrieval) и dev-инструменты
make install-all

# корпус W3C -> чанки -> индекс
make ingest
make index

# проверки
make lint
make test
make eval-gate

# API и UI
cp .env.example .env    # укажите LLM_API_KEY и LLM_MODEL
make serve              # http://127.0.0.1:8000
cd frontend && npm install && npm run dev   # http://127.0.0.1:5173

# или всё в Docker
docker compose up --build                   # http://127.0.0.1:8000

# аудит HTML
curl -X POST http://127.0.0.1:8000/api/audit \
  -H 'Content-Type: application/json' \
  -d '{"html":"<img src=\"x.png\">"}'
```

Эндпоинты: `POST /api/chat` (SSE), `POST /api/audit` (JSON),
`GET /api/health`, `GET /api/sc/{sc_id}`. Настройки — через `.env`
(см. [`.env.example`](.env.example)). Evals: `make eval`, `make eval-chunking`,
`make eval-gate`; отчёт — [`evals/REPORT.md`](evals/REPORT.md).

### Ограничения и дальше

- React/TSX-компоненты пока не принимаются; план — sandboxed SSR или рендер в
  Chromium.
- В корпусе нет HTML-техник (например, H67 для `alt=""`) — вопросы о конкретных
  техниках могут получить отказ; добавить techniques в корпус.
- Production использует hybrid retrieval, хотя eval показывает vector-only
  лучше; перевод запросов не подключён в serving-путь.
- Нет набора 10–15 audit-сниппетов и ручного VoiceOver-прохода.

### Корпус

- Снимок WCAG 2.2: `2026-12-02`; 86 критериев; 783 чанка (89 нормативных,
  694 Understanding).
- Индекс: LanceDB `data/index/lancedb`, 783 вектора по 384 измерения
  (`intfloat/multilingual-e5-small`), ~1.8 MB; токены BM25 —
  `data/index/bm25_tokens.json`.
- Источники и лицензия: [`data/raw/SOURCES.md`](data/raw/SOURCES.md),
  [`NOTICE.md`](NOTICE.md).

### Документация

- [`docs/OVERVIEW.md`](docs/OVERVIEW.md) — краткий обзор проекта (RU/EN)
- [`docs/ACCESSIBILITY.md`](docs/ACCESSIBILITY.md) — доступность интерфейса
- [`docs/HANDOFF.md`](docs/HANDOFF.md) — состояние проекта и roadmap
- [`docs/DEPLOY_MODAL.md`](docs/DEPLOY_MODAL.md), [`docs/DEPLOY_ORACLE.md`](docs/DEPLOY_ORACLE.md), [`docs/DEPLOY_RENDER.md`](docs/DEPLOY_RENDER.md) — деплой
- [`evals/REPORT.md`](evals/REPORT.md) — evals и анализ

### Структура

```
src/wcag_assistant/   пакет приложения (config, ingest, index, retrieval,
                      generation, audit, api, i18n)
tests/                Python-тесты
evals/                golden-набор, харнесс и отчёты
frontend/             React + TypeScript + Mantine UI
data/raw/             датированные снимки источников W3C
docs/                 документация и ассеты (скриншоты, GIF, social preview)
```

### Лицензия и W3C

Код — MIT ([`LICENSE`](LICENSE)). Проект использует материалы W3C (WCAG 2.2 и
Understanding); атрибуция и условия — в [`NOTICE.md`](NOTICE.md).

---

# English

<p align="center">
  <img src="docs/assets/logo.svg" alt="" width="64" height="64">
</p>

A multilingual (RU / UA / EN) WCAG 2.2 accessibility assistant for developers.
It answers from the official W3C corpus, cites success criteria, and validates
every citation in code. When the sources do not contain the answer, it says so.
The second mode is a **static HTML audit**: axe-core findings from an isolated
offline browser with grounded explanations.

**Live demo:** <https://nickybondarinno--wcag-assistant-api.modal.run/> — landing,
`/chat` and `/audit`.  
Free hosting (Modal, scale-to-zero): the first request after sleep takes
~15–20 s; an audit with the free LLM can take up to a minute.

### Try it in 60 seconds

1. Open <https://nickybondarinno--wcag-assistant-api.modal.run/>.
2. Go to `/chat`, click an example question and get an answer with `[1]` and
   source cards; open a W3C link.
3. Ask an off-topic question (“Як приготувати борщ?”) — the assistant refuses
   and hides the source list.
4. Open `/audit` → “Вставити приклад” → “Перевірити HTML” — see violations with
   explanations and fixes.
5. Paste `<html><body><a>Placeholder</a></body></html>` — see `document-title`
   (2.4.2), `html-has-lang` (3.1.1) and `anchor-without-href` (4.1.2).
6. Check GitHub Actions and [`evals/REPORT.md`](evals/REPORT.md).

### Why

LLMs sound confident about WCAG numbers and wording but make mistakes, and a
normal chatbot gives no way to verify the source. This project:

- **Grounds answers** in a dated WCAG 2.2 + Understanding snapshot (86 success
  criteria, 783 chunks) instead of model memory.
- **Validates citations:** an answer without a valid `[n]` marker is rejected —
  one retry, then a refusal; links open `w3.org`.
- **Refuses honestly:** off-topic or unsupported questions get a refusal with no
  source list.
- **Audits HTML:** sanitize a snippet, run axe-core in offline Chromium, explain
  and fix with citations. React/TSX is not supported yet (needs a sandboxed
  renderer).

### Features

- Streaming SSE chat with source cards and clickable citations (`/chat`).
- Three languages; Ukrainian is the default UI locale; answers follow the
  question language.
- HTML audit (`/audit`): `html-has-lang`, `document-title`, `image-alt`,
  `color-contrast`, `button-name`, custom `anchor-without-href` and other
  axe-core WCAG A/AA rules.
- Accessible UI: light Mantine theme, skip link, live regions, keyboard
  support, 320px/200% reflow, `prefers-reduced-motion`, axe e2e tests.
- Prompt-injection guard and system-prompt-leak protection, input/output
  limits, rate limiting, offline browser with network blocked and user scripts
  stripped.
- Pydantic validation for requests and events, structured JSON audit output,
  prompt versions in logs, an OpenRouter-compatible async LLM client with retry.
- Observability: JSON logs, optional Langfuse tracing, latency/cost report
  (`make cost`).
- CI/CD: GitHub Actions → tests, Docker build → automatic Modal deploy on green
  `main`.

### How it works

**Chat:**

```mermaid
flowchart LR
  Q[Question RU / UA / EN] --> R[Retrieval: e5 + BM25 + RRF + rerank]
  W[WCAG 2.2 snapshot] --> I[783 chunks → LanceDB + BM25 index]
  I --> R
  R --> C[Context with numbered sources]
  C --> L[LLM]
  L --> V[Citation validation / retry / refusal]
  V --> U[SSE → React UI]
```

**HTML audit:**

```mermaid
flowchart LR
  H[Static HTML] --> S[Sanitize: no scripts or on* handlers]
  S --> A[Offline Chromium + axe-core]
  A --> G[LangGraph: parse → axe → retrieve → explain → validate]
  G --> O[Violations + explanations + sources]
```

More: [`docs/OVERVIEW.md`](docs/OVERVIEW.md),
[`docs/PROJECT_STRUCTURE.md`](docs/PROJECT_STRUCTURE.md),
[`docs/HANDOFF.md`](docs/HANDOFF.md).

### Quality and checks

| Check | Result |
| --- | --- |
| Python tests | **143** (pytest), ruff/format clean |
| Frontend | **21** Vitest/jest-axe, **5** Playwright + axe e2e; eslint/build clean |
| Retrieval evals | vector-only (A) hit@5 **0.800**; BM25-only 0.400; hybrid RRF 0.733; hybrid+rerank 0.767 |
| CI/CD | lint/test/frontend/docker on pushes and PRs; auto-deploy to Modal on green `main` |
| Deployment | Modal Starter: $30/month free compute, no card |

Evals and caveats are documented in [`evals/REPORT.md`](evals/REPORT.md): the
golden set is still a draft, answer evals are pending, and production still uses
hybrid retrieval although vector-only scored best.

### Stack

Python 3.12, pydantic v2, FastAPI, LanceDB, fastembed, Flashrank, Playwright +
axe-core, LangGraph, React 19 + TypeScript + Vite + Mantine, Docker, Modal,
GitHub Actions.

### Quick start

```bash
make install-all        # runtime, ML/retrieval extras and dev tools
make ingest             # W3C snapshot -> chunks
make index              # embeddings -> LanceDB + BM25 tokens
make lint && make test && make eval-gate

cp .env.example .env    # set LLM_API_KEY and LLM_MODEL
make serve              # http://127.0.0.1:8000
cd frontend && npm install && npm run dev   # http://127.0.0.1:5173

# or everything in Docker
docker compose up --build                   # http://127.0.0.1:8000

# HTML audit
curl -X POST http://127.0.0.1:8000/api/audit \
  -H 'Content-Type: application/json' \
  -d '{"html":"<img src=\"x.png\">"}'
```

Endpoints: `POST /api/chat` (SSE), `POST /api/audit` (JSON), `GET /api/health`,
`GET /api/sc/{sc_id}`. Settings live in `.env` (see [`.env.example`](.env.example)).
Evals: `make eval`, `make eval-chunking`, `make eval-gate`; report in
[`evals/REPORT.md`](evals/REPORT.md).

### Limitations and next steps

- React/TSX components are not accepted yet; planned fix is sandboxed SSR or
  Chromium rendering.
- The corpus lacks HTML techniques (e.g. H67 for `alt=""`), so questions about
  specific techniques may be refused; add techniques to the corpus.
- Production still uses hybrid retrieval although evals favour vector-only;
  query translation is not wired into serving yet.
- The 10–15 snippet audit eval set and a manual VoiceOver pass are still open.

### Corpus

- WCAG 2.2 snapshot: `2026-12-02`; 86 success criteria; 783 chunks (89
  normative, 694 Understanding).
- Index: LanceDB `data/index/lancedb`, 783 vectors of 384 dimensions
  (`intfloat/multilingual-e5-small`), ~1.8 MB; BM25 tokens in
  `data/index/bm25_tokens.json`.
- Sources and license: [`data/raw/SOURCES.md`](data/raw/SOURCES.md),
  [`NOTICE.md`](NOTICE.md).

### Documentation

- [`docs/OVERVIEW.md`](docs/OVERVIEW.md) — one-page project overview (RU/EN)
- [`docs/ACCESSIBILITY.md`](docs/ACCESSIBILITY.md) — UI accessibility
- [`docs/HANDOFF.md`](docs/HANDOFF.md) — current state and roadmap
- [`docs/DEPLOY_MODAL.md`](docs/DEPLOY_MODAL.md), [`docs/DEPLOY_ORACLE.md`](docs/DEPLOY_ORACLE.md), [`docs/DEPLOY_RENDER.md`](docs/DEPLOY_RENDER.md) — deployment
- [`evals/REPORT.md`](evals/REPORT.md) — evals and analysis

### Layout

```
src/wcag_assistant/   application package (config, ingest, index, retrieval,
                      generation, audit, api, i18n)
tests/                Python tests
evals/                golden set, harness and reports
frontend/             React + TypeScript + Mantine UI
data/raw/             dated snapshots of W3C sources
docs/                 documentation and assets (screenshots, GIFs, social preview)
```

### License and W3C material

Code is MIT licensed ([`LICENSE`](LICENSE)). The project uses W3C material
(WCAG 2.2 and Understanding); attribution and terms are in
[`NOTICE.md`](NOTICE.md).
