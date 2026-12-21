# WCAG Assistant — обзор проекта / Project overview

**Live demo:** <https://nickybondarinno--wcag-assistant-api.modal.run/> (лендинг, `/chat`, `/audit`)  
**Repository:** <https://github.com/b11dg/wcag-assistant>  
**На русском** · [English](#english)

---

## По-русски

### Что это

Многоязычный (RU / UA / EN) ассистент по доступности WCAG 2.2 для разработчиков.
Отвечает только по официальному корпусу W3C, цитирует критерии успеха и
проверяет каждую цитату кодом. Если ответа в источниках нет — честно отказывает.
Второй режим — **аудит статического HTML**: находит нарушения axe-core в
изолированном офлайн-браузере и объясняет их со ссылками на WCAG.

### Проблема и решение

LLM уверенно называют номера критериев и формулировки, но ошибаются; обычный
чат не даёт проверить, откуда взят ответ. Проект решает это так:

- **Grounding:** ответы строятся по снимку WCAG 2.2 + Understanding (86
  критериев, 783 чанка), а не по памяти модели.
- **Проверка цитат:** ответ без валидной ссылки `[n]` не принимается — один
  retry, затем отказ; ссылки ведут на `w3.org`.
- **Честный отказ:** вне темы или без опоры — отказ без списка источников.
- **Аудит HTML:** paste-in фрагмент → axe-core → объяснение + исправление с
  цитатами; React/TSX пока не поддерживается (нужен sandbox-рендерер).

### Что умеет

- Чат с SSE-стримингом, источниками и кликабельными цитатами (`/chat`).
- Три языка; украинский — язык интерфейса по умолчанию; ответ на языке вопроса.
- Аудит HTML (`/audit`): `html-has-lang`, `document-title`, `image-alt`,
  `color-contrast`, `button-name`, custom `anchor-without-href` и другие правила
  axe-core WCAG A/AA.
- Доступность интерфейса: светлая Mantine-тема, skip-link, live-regions,
  клавиатура, 320px/200%, `prefers-reduced-motion`, axe e2e-тесты.
- Prompt-injection guard, лимиты входа/выхода, rate limit, офлайн-браузер без
  сети и без пользовательских скриптов.
- CI/CD: GitHub Actions → тесты, сборка Docker → автодеплой на Modal после
  зелёного `main`.

### Как устроено

1. **Данные:** датированный снимок W3C → чанки → эмбеддинги
   `intfloat/multilingual-e5-small` (LanceDB) + BM25-токены.
2. **Чат:** гибридный поиск (векторы + BM25 + RRF + Flashrank) → контекст с
   нумерованными источниками → LLM → валидация цитат → SSE.
3. **Аудит:** санитайз HTML → headless Chromium offline + axe-core → LangGraph
   (`parse_input → run_axe → retrieve_criteria → explain_and_fix →
   validate_citations`) → JSON с нарушением, объяснением, фиксом и источниками.
4. **Доставка:** многостадийный Docker (индекс, модели и Chromium внутри образа),
   FastAPI + React, Modal (scale-to-zero, бесплатные кредиты), GitHub Actions.

### Проверки и результаты

- **143 Python-теста**, **21 Vitest/jest-axe**, **5 Playwright + axe** e2e;
  ruff/format/eslint/build зелёные; retrieval gate в CI.
- Evals (`evals/REPORT.md`): лучший retrieval — vector-only (A) hit@5 = 0.800;
  BM25-only 0.400; hybrid RRF 0.733; hybrid+rerank 0.767. Golden-набор пока
  черновик, answer-eval ещё впереди; это честно зафиксировано.
- Деплой: Modal Starter ($30/мес бесплатных кредитов, без карты); первый запрос
  после сна ~15–20 с, аудит с бесплатной LLM может занять до минуты.

### Ограничения и следующие шаги

- React/TSX-компоненты пока не принимаются; план — sandboxed SSR/рендер в
  Chromium.
- В корпусе нет HTML-техник (например, H67 для `alt=""`) — вопросы про
  конкретные техники могут получить отказ; добавить techniques в корпус.
- Production использует hybrid retrieval, хотя eval показывает vector-only
  лучше; перевод запросов не подключён в serving-путь.
- Нет полного набора 10–15 audit-сниппетов; ручной VoiceOver-проход не сделан.

### Чек-лист проверяющего (60 секунд)

1. Открыть <https://nickybondarinno--wcag-assistant-api.modal.run/>.
2. `/chat` → кликнуть пример вопроса → увидеть ответ с `[1]` и карточками
   источников → открыть ссылку на W3C.
3. Спросить «Як приготувати борщ?» → увидеть отказ без списка источников.
4. `/audit` → «Вставити приклад» → «Перевірити HTML» → нарушения с объяснением.
5. Вставить `<html><body><a>Placeholder</a></body></html>` → `document-title`,
   `html-has-lang`, `anchor-without-href`.
6. Заглянуть в GitHub Actions и `evals/REPORT.md`.

Подробности: [`README.md`](../README.md), [`docs/ACCESSIBILITY.md`](ACCESSIBILITY.md),
[`docs/HANDOFF.md`](HANDOFF.md), [`evals/REPORT.md`](../evals/REPORT.md).

---

## English

### What it is

A multilingual (RU / UA / EN) WCAG 2.2 accessibility assistant for developers.
It answers only from the official W3C corpus, cites success criteria, and
validates every citation in code. When the sources do not contain the answer,
it refuses instead of inventing one. The second mode is a **static HTML audit**:
axe-core findings from an isolated offline browser with grounded explanations.

### Problem and solution

LLMs sound confident about WCAG numbers and wording but make mistakes, and a
normal chatbot gives no way to verify the source. This project:

- **Grounds answers** in a dated WCAG 2.2 + Understanding snapshot (86 success
  criteria, 783 chunks) instead of model memory.
- **Validates citations:** an answer without a valid `[n]` marker is rejected —
  one retry, then a refusal; links open `w3.org`.
- **Refuses honestly:** off-topic or unsupported questions get a refusal with no
  source list.
- **Audits HTML:** paste a snippet → axe-core → explanation and fix with
  citations; React/TSX is not supported yet (needs a sandboxed renderer).

### What it does

- Streaming SSE chat with sources and clickable citations (`/chat`).
- Three languages; Ukrainian is the default UI locale; answers follow the
  question language.
- HTML audit (`/audit`): `html-has-lang`, `document-title`, `image-alt`,
  `color-contrast`, `button-name`, custom `anchor-without-href` and other
  axe-core WCAG A/AA rules.
- Accessible UI: light Mantine theme, skip link, live regions, keyboard
  support, 320px/200% reflow, `prefers-reduced-motion`, axe e2e tests.
- Prompt-injection guard, input/output limits, rate limiting, offline browser
  with network blocked and user scripts stripped.
- CI/CD: GitHub Actions → tests, Docker build → automatic Modal deploy on green
  `main`.

### How it works

1. **Data:** dated W3C snapshot → chunks → `intfloat/multilingual-e5-small`
   embeddings (LanceDB) + BM25 tokens.
2. **Chat:** hybrid retrieval (vectors + BM25 + RRF + Flashrank) → context with
   numbered sources → LLM → citation validation → SSE.
3. **Audit:** sanitize HTML → headless Chromium offline + axe-core → LangGraph
   (`parse_input → run_axe → retrieve_criteria → explain_and_fix →
   validate_citations`) → JSON with violation, explanation, fix and sources.
4. **Delivery:** multi-stage Docker (index, models and Chromium baked in),
   FastAPI + React, Modal (scale-to-zero, free credits), GitHub Actions.

### Checks and results

- **143 Python tests**, **21 Vitest/jest-axe**, **5 Playwright + axe** e2e;
  ruff/format/eslint/build green; retrieval gate in CI.
- Evals (`evals/REPORT.md`): best retrieval is vector-only (A), hit@5 = 0.800;
  BM25-only 0.400; hybrid RRF 0.733; hybrid+rerank 0.767. The golden set is a
  draft and answer evals are still pending; this is stated explicitly.
- Deployment: Modal Starter ($30/month free compute, no card); first request
  after sleep ~15–20 s, audit with the free LLM can take up to a minute.

### Limitations and next steps

- React/TSX components are not accepted yet; planned fix is sandboxed SSR or
  Chromium rendering.
- The corpus lacks HTML techniques (e.g. H67 for `alt=""`), so questions about
  specific techniques may be refused; add techniques to the corpus.
- Production still uses hybrid retrieval although evals favour vector-only;
  query translation is not wired into serving yet.
- The 10–15 snippet audit eval set and a manual VoiceOver pass are still open.

### Reviewer checklist (60 seconds)

1. Open <https://nickybondarinno--wcag-assistant-api.modal.run/>.
2. `/chat` → click an example question → see the answer with `[1]` and source
   cards → open a W3C link.
3. Ask “Як приготувати борщ?” → see a refusal with no source list.
4. `/audit` → “Вставити приклад” → “Перевірити HTML” → violations with
   explanations.
5. Paste `<html><body><a>Placeholder</a></body></html>` → `document-title`,
   `html-has-lang`, `anchor-without-href`.
6. Check GitHub Actions and `evals/REPORT.md`.

More: [`README.md`](../README.md), [`docs/ACCESSIBILITY.md`](ACCESSIBILITY.md),
[`docs/HANDOFF.md`](HANDOFF.md), [`evals/REPORT.md`](../evals/REPORT.md).
