# Структура проекта / Project structure

Документ описывает каждую папку и каждый файл: что это и зачем нужно.
The document describes every folder and file: what it is and why it exists.

---

## Русский

### Корень репозитория

| Путь | Что это | Зачем |
| --- | --- | --- |
| `README.md` | Главная страница проекта | Кратко объясняет продукт, языки, стек, быстрый старт и ссылки на документацию. Двуязычный: сначала русский, затем английский. |
| `NOTICE.md` | Атрибуция W3C | Указывает источники WCAG 2.2 и лицензию W3C Document License, отделяет текст W3C от собственного контента. Двуязычный. |
| `LICENSE` | Лицензия кода | Стандартный текст MIT. Это юридический текст, поэтому он не переводится. |
| `pyproject.toml` | Конфигурация Python-проекта | Метаданные пакета, зависимости (core + extras), настройки `ruff`, `pytest`, `mypy`, сборка через hatchling. |
| `uv.lock` | Lock-файл зависимостей | Фиксирует точные версии всех пакетов (включая extras). Нужен для воспроизводимых сборок и CI (`uv sync --locked`). |
| `.python-version` | Версия Python | Говорит `uv` использовать Python 3.12; совпадает с `requires-python`. |
| `.env.example` | Пример переменных окружения | Шаблон для `.env`: модели, ключи, локали, параметры поиска. Реальный `.env` не коммитится. |
| `.gitignore` | Исключения Git | Не коммитить `.env`, `.venv`, кэши, артефакты индекса, `node_modules`, а также внутренний `PLAN.md`. |
| `Makefile` | Короткие команды | `make install`, `lint`, `format`, `test`, `ingest`, `index`, `eval`, `serve`. Единая точка входа для разработки. |
| `PLAN.md` | Внутренний рабочий план | Не часть репозитория: добавлен в `.gitignore` и не коммитится. |

### `.github/`

| Путь | Что это | Зачем |
| --- | --- | --- |
| `.github/workflows/ci.yml` | GitHub Actions workflow | На push и pull request ставит зависимости через `uv`, запускает `ruff check`, `ruff format --check` и `pytest`. |

### `src/wcag_assistant/` — пакет приложения

| Путь | Что это | Зачем |
| --- | --- | --- |
| `__init__.py` | Инициализация пакета | Хранит `__version__`; делает пакет импортируемым. |
| `config.py` | Настройки | `Settings(BaseSettings)` из `pydantic-settings`: модели, ключи, локали, параметры retrieval. Валидирует `SUPPORTED_LOCALES`/`DEFAULT_LOCALE` и связь `rerank_top_n ≤ retrieve_k`. |
| `schemas.py` | Общие типы | `Locale` (`ru`, `ua`, `en`) и маппинг на BCP-47-тег для HTML `lang`. Позже сюда добавятся модели чанков, источников и событий чата. |
| `observability.py` | Наблюдаемость | Заглушка под структурированные JSON-логи и трассировку Langfuse (M8). |
| `ingest/__init__.py` | Подпакет ингеста | Заглушка; в M1 появятся `fetch.py`, `parse_wcag.py`, `parse_understanding.py`, `chunk.py`. |
| `index/__init__.py` | Подпакет индексации | Заглушка; в M2 появятся `embedder.py` и `build.py` (LanceDB + BM25). |
| `retrieval/__init__.py` | Подпакет поиска | Заглушка; в M3 появятся `tokenizer.py`, `bm25.py`, `vector.py`, `fusion.py`, `rerank.py`, `query_prep.py`, `pipeline.py`. |
| `generation/__init__.py` | Подпакет генерации | Заглушка; в M4 появятся `llm.py`, `prompts.py`, `answer.py`, `citations.py`. |
| `api/__init__.py` | Подпакет API | Заглушка; в M6 появятся `main.py`, `routes.py`, `sse.py`, `limits.py`. |
| `i18n/__init__.py` | Подпакет локализации | Заглушка; здесь будут определение языка и словари строк RU/UA/EN. |

### `tests/`

| Путь | Что это | Зачем |
| --- | --- | --- |
| `test_config.py` | Тесты конфигурации | Проверяют локали, дедупликацию, ошибки валидации и маппинг `ua → uk` для HTML `lang`. Тесты не читают реальный `.env`. |

### `data/`

| Путь | Что это | Зачем |
| --- | --- | --- |
| `data/raw/` | Сырые источники W3C | Датированные снимки `wcag.json` и Understanding-страниц; здесь же будет `SOURCES.md`. |
| `data/raw/.gitkeep` | Пустой файл-заглушка | Git не хранит пустые папки. `.gitkeep` — это не «GitKeeper», а пустой маркер, чтобы папка попала в репозиторий. |
| `data/processed/` | Производные данные | `chunks.jsonl` и другие артефакты ингеста. Содержимое игнорируется Git. |
| `data/processed/.gitkeep` | Маркер пустой папки | Та же причина: сохранить структуру папки в Git. |

### `evals/`, `frontend/`, `docs/`, `scripts/`

| Путь | Что это | Зачем |
| --- | --- | --- |
| `evals/` | Eval-харнесс | Golden-набор вопросов, скрипты запуска, метрики и отчёты (M5). |
| `evals/.gitkeep` | Маркер пустой папки | Сохраняет папку в Git до появления файлов. |
| `frontend/` | Веб-интерфейс | React + TypeScript + Vite; локализация RU/UA/EN (M7). |
| `frontend/.gitkeep` | Маркер пустой папки | Сохраняет папку в Git. |
| `docs/` | Документация | Архитектура, заметки о доступности, структура проекта. |
| `docs/.gitkeep` | Маркер пустой папки | Будет удалён, когда в папке появятся реальные документы. |
| `scripts/` | Вспомогательные скрипты | Например, проверка ссылок (`check_links.py`). |
| `scripts/.gitkeep` | Маркер пустой папки | Сохраняет папку в Git. |

### Что такое `.gitkeep`

Git не отслеживает пустые директории. Чтобы папка существовала в репозитории до
появления файлов, кладут пустой `.gitkeep`. Это соглашение, а не функция Git:
подойдёт любой файл, но `.gitkeep` — распространённый вариант.

---

## English

### Repository root

| Path | What it is | Why it exists |
| --- | --- | --- |
| `README.md` | Project landing page | Explains the product, languages, stack, quick start and links to docs. Bilingual: Russian first, then English. |
| `NOTICE.md` | W3C attribution | Lists WCAG 2.2 sources and the W3C Document License, and separates W3C text from project content. Bilingual. |
| `LICENSE` | Code license | Standard MIT text. Legal text, so it is not translated. |
| `pyproject.toml` | Python project config | Package metadata, dependencies (core + extras), `ruff`, `pytest`, `mypy` settings, hatchling build. |
| `uv.lock` | Dependency lockfile | Pins exact versions of all packages (including extras) for reproducible builds and CI (`uv sync --locked`). |
| `.python-version` | Python version pin | Tells `uv` to use Python 3.12; matches `requires-python`. |
| `.env.example` | Environment template | Template for `.env`: models, keys, locales, retrieval settings. The real `.env` is never committed. |
| `.gitignore` | Git exclusions | Keeps out `.env`, `.venv`, caches, index artifacts, `node_modules`, and the internal `PLAN.md`. |
| `Makefile` | Task shortcuts | `make install`, `lint`, `format`, `test`, `ingest`, `index`, `eval`, `serve`. A single dev entry point. |
| `PLAN.md` | Internal working plan | Not part of the repository: gitignored and not committed. |

### `.github/`

| Path | What it is | Why it exists |
| --- | --- | --- |
| `.github/workflows/ci.yml` | GitHub Actions workflow | On push and pull request it installs dependencies via `uv` and runs `ruff check`, `ruff format --check`, and `pytest`. |

### `src/wcag_assistant/` — application package

| Path | What it is | Why it exists |
| --- | --- | --- |
| `__init__.py` | Package init | Holds `__version__`; makes the package importable. |
| `config.py` | Settings | `Settings(BaseSettings)` from `pydantic-settings`: models, keys, locales, retrieval parameters. Validates `SUPPORTED_LOCALES`/`DEFAULT_LOCALE` and `rerank_top_n ≤ retrieve_k`. |
| `schemas.py` | Shared types | `Locale` (`ru`, `ua`, `en`) and its BCP-47 mapping for the HTML `lang` attribute. Chunk, source and chat event models will be added later. |
| `observability.py` | Observability | Placeholder for structured JSON logs and optional Langfuse tracing (M8). |
| `ingest/__init__.py` | Ingestion subpackage | Placeholder; M1 adds `fetch.py`, `parse_wcag.py`, `parse_understanding.py`, `chunk.py`. |
| `index/__init__.py` | Indexing subpackage | Placeholder; M2 adds `embedder.py` and `build.py` (LanceDB + BM25). |
| `retrieval/__init__.py` | Retrieval subpackage | Placeholder; M3 adds `tokenizer.py`, `bm25.py`, `vector.py`, `fusion.py`, `rerank.py`, `query_prep.py`, `pipeline.py`. |
| `generation/__init__.py` | Generation subpackage | Placeholder; M4 adds `llm.py`, `prompts.py`, `answer.py`, `citations.py`. |
| `api/__init__.py` | API subpackage | Placeholder; M6 adds `main.py`, `routes.py`, `sse.py`, `limits.py`. |
| `i18n/__init__.py` | Localization subpackage | Placeholder; will hold language detection and RU/UA/EN string catalogs. |

### `tests/`

| Path | What it is | Why it exists |
| --- | --- | --- |
| `test_config.py` | Config tests | Verify locales, deduplication, validation errors, and the `ua → uk` HTML `lang` mapping. Tests never read a real `.env`. |

### `data/`

| Path | What it is | Why it exists |
| --- | --- | --- |
| `data/raw/` | Raw W3C sources | Dated snapshots of `wcag.json` and Understanding pages; will also hold `SOURCES.md`. |
| `data/raw/.gitkeep` | Empty placeholder | Git does not track empty directories. `.gitkeep` is not a tool name: it is an empty marker that keeps the folder in the repository. |
| `data/processed/` | Derived data | `chunks.jsonl` and other ingestion artifacts. Gitignored. |
| `data/processed/.gitkeep` | Empty-folder marker | Keeps the folder in Git. |

### `evals/`, `frontend/`, `docs/`, `scripts/`

| Path | What it is | Why it exists |
| --- | --- | --- |
| `evals/` | Evaluation harness | Golden question set, runners, metrics and reports (M5). |
| `evals/.gitkeep` | Empty-folder marker | Keeps the folder in Git until real files exist. |
| `frontend/` | Web UI | React + TypeScript + Vite; RU/UA/EN localization (M7). |
| `frontend/.gitkeep` | Empty-folder marker | Keeps the folder in Git. |
| `docs/` | Documentation | Architecture, accessibility notes, project structure. |
| `docs/.gitkeep` | Empty-folder marker | Will be removed once real documents exist. |
| `scripts/` | Helper scripts | For example, link checking (`check_links.py`). |
| `scripts/.gitkeep` | Empty-folder marker | Keeps the folder in Git. |

### What `.gitkeep` is

Git does not track empty directories. To keep a folder in the repository before it
has real files, an empty `.gitkeep` is added. It is a convention, not a Git
feature: any file would work, but `.gitkeep` is the common choice.
