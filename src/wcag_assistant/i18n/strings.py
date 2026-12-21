# ruff: noqa: RUF001
"""Localized user-facing strings for refusal and input errors.

The refusal sentences are part of the answer prompt contract: the model is
told to return exactly these strings when the sources do not answer the
question. Keep prompt and code in sync when changing them.
"""

from __future__ import annotations

from wcag_assistant.schemas import Locale

REFUSAL_MESSAGES: dict[Locale, str] = {
    Locale.RU: "Я не нашёл ответа в доступных источниках WCAG 2.2.",
    Locale.UA: "Я не знайшов відповіді в доступних джерелах WCAG 2.2.",
    Locale.EN: "I could not find this in the WCAG 2.2 sources I have.",
}

EMPTY_QUESTION_MESSAGES: dict[Locale, str] = {
    Locale.RU: "Введите вопрос.",
    Locale.UA: "Введіть питання.",
    Locale.EN: "Please enter a question.",
}

QUESTION_TOO_LONG_MESSAGES: dict[Locale, str] = {
    Locale.RU: "Вопрос слишком длинный.",
    Locale.UA: "Питання занадто довге.",
    Locale.EN: "The question is too long.",
}

GENERIC_ERROR_MESSAGES: dict[Locale, str] = {
    Locale.RU: "Не удалось получить ответ. Попробуйте ещё раз.",
    Locale.UA: "Не вдалося отримати відповідь. Спробуйте ще раз.",
    Locale.EN: "Could not get an answer. Please try again.",
}


def refusal(locale: Locale) -> str:
    return REFUSAL_MESSAGES[locale]


def empty_question(locale: Locale) -> str:
    return EMPTY_QUESTION_MESSAGES[locale]


def question_too_long(locale: Locale) -> str:
    return QUESTION_TOO_LONG_MESSAGES[locale]


def generic_error(locale: Locale) -> str:
    return GENERIC_ERROR_MESSAGES[locale]


API_MESSAGES: dict[str, dict[Locale, str]] = {
    "body_too_large": {
        Locale.RU: "Слишком большой запрос.",
        Locale.UA: "Занадто великий запит.",
        Locale.EN: "Request body is too large.",
    },
    "rate_limited": {
        Locale.RU: "Слишком много запросов. Попробуйте позже.",
        Locale.UA: "Забагато запитів. Спробуйте пізніше.",
        Locale.EN: "Too many requests. Try again later.",
    },
    "index_unavailable": {
        Locale.RU: "Индекс недоступен.",
        Locale.UA: "Індекс недоступний.",
        Locale.EN: "The index is unavailable.",
    },
    "criterion_not_found": {
        Locale.RU: "Критерий не найден.",
        Locale.UA: "Критерій не знайдено.",
        Locale.EN: "Criterion not found.",
    },
    "not_found": {
        Locale.RU: "Ресурс не найден.",
        Locale.UA: "Ресурс не знайдено.",
        Locale.EN: "Resource not found.",
    },
    "validation_error": {
        Locale.RU: "Некорректный запрос.",
        Locale.UA: "Некоректний запит.",
        Locale.EN: "Invalid request.",
    },
    "internal_error": {
        Locale.RU: "Внутренняя ошибка.",
        Locale.UA: "Внутрішня помилка.",
        Locale.EN: "Internal error.",
    },
    "invalid_html": {
        Locale.RU: "Вставьте HTML-фрагмент для проверки.",
        Locale.UA: "Вставте HTML-фрагмент для перевірки.",
        Locale.EN: "Paste an HTML snippet to audit.",
    },
    "html_too_large": {
        Locale.RU: "HTML-фрагмент слишком большой.",
        Locale.UA: "HTML-фрагмент занадто великий.",
        Locale.EN: "The HTML snippet is too large.",
    },
    "audit_failed": {
        Locale.RU: "Не удалось проверить HTML. Попробуйте ещё раз.",
        Locale.UA: "Не вдалося перевірити HTML. Спробуйте ще раз.",
        Locale.EN: "Could not audit the HTML. Please try again.",
    },
    "audit_timeout": {
        Locale.RU: "Проверка HTML заняла слишком много времени.",
        Locale.UA: "Перевірка HTML зайняла занадто багато часу.",
        Locale.EN: "The HTML audit timed out.",
    },
    "llm_not_configured": {
        Locale.RU: "LLM не настроена: укажите LLM_MODEL и LLM_API_KEY.",
        Locale.UA: "LLM не налаштована: вкажіть LLM_MODEL і LLM_API_KEY.",
        Locale.EN: "The LLM is not configured: set LLM_MODEL and LLM_API_KEY.",
    },
}


def api_message(code: str, locale: Locale) -> str:
    return API_MESSAGES[code][locale]
