# WCAG/ARIA Assistant

Многоязычный ассистент по доступности для разработчиков. Отвечает на вопросы о
WCAG 2.2 на **русском**, **украинском** или **английском** языке, опирается только
на официальные материалы W3C и цитирует конкретные критерии успеха со ссылками.
Если в источниках ответа нет — честно сообщает об этом.

> Статус: этап **M0 (каркас проекта)**. Логика поиска и генерации появится в
> следующих этапах; сейчас настроены пакет, конфигурация, тесты, линтер и CI.

## Языки

- Интерфейс и ответы: `ru`, `uk`, `en` (английский — также язык корпуса W3C).
- Язык ответа определяется языком вопроса.
- Набор поддерживаемых локалей задаётся через `SUPPORTED_LOCALES`, локаль по
  умолчанию — через `DEFAULT_LOCALE`.

## Что умеет (объём v1)

- Ответы по критериям успеха WCAG 2.2 и документам Understanding.
- Гибридный поиск (векторы + BM25), слияние RRF и реранкинг.
- Цитаты, проверяемые кодом по найденным фрагментам.
- Потоковый API (SSE) и доступный веб-интерфейс.

## Стек

Python 3.12, pydantic v2, FastAPI, LanceDB, fastembed, Flashrank, React +
TypeScript + Vite. Тяжёлые ML-зависимости вынесены в опциональные extras
(`ingest`, `llm`, `retrieval`).

## Быстрый старт

```bash
# core runtime + dev tools
make install

# линтер и тесты
make lint
make test
```

Полный набор зависимостей (включая ML/retrieval):

```bash
make install-all
```

На Intel macOS часть ML-зависимостей может требовать Docker из-за отсутствия
готовых колёс `onnxruntime`; см. `docs/` по мере развития проекта.

## Структура

```
src/wcag_assistant/   пакет приложения (config, schemas, ingest, index, retrieval,
                      generation, api, i18n)
tests/                автотесты
evals/                golden-набор и eval-харнесс
frontend/             React + TypeScript интерфейс
data/raw/             датированные снимки источников W3C
data/processed/       производные артефакты (в .gitignore)
docs/                 архитектура и заметки о доступности
```

## Документация W3C и лицензия

Проект использует материалы W3C (WCAG 2.2 и Understanding). Атрибуция и условия
описаны в [`NOTICE.md`](NOTICE.md). Код проекта распространяется по лицензии MIT
([`LICENSE`](LICENSE)).

---

## English summary

A multilingual (RU/UK/EN) accessibility assistant for developers. It answers
WCAG 2.2 questions in the language of the question, grounds every answer in
official W3C material, and cites the exact success criteria. If the sources do
not contain the answer, it says so. **Status: M0 scaffold.**

Using W3C material is covered in [`NOTICE.md`](NOTICE.md); the code is MIT
licensed ([`LICENSE`](LICENSE)).
