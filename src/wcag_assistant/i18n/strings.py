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
