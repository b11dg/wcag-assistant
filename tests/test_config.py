"""Tests for :mod:`wcag_assistant.config`.

These cover the pure configuration logic (locale parsing and validation) that
later milestones depend on. The tests never read a real ``.env`` file.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from wcag_assistant.config import Settings
from wcag_assistant.schemas import Locale


def test_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.locales == (Locale.RU, Locale.UA, Locale.EN)
    assert settings.default_locale is Locale.RU
    assert settings.embed_model == "intfloat/multilingual-e5-small"
    assert settings.enable_query_translation is True
    assert settings.retrieve_k == 20
    assert settings.rerank_top_n == 5


def test_locales_are_normalized_and_deduplicated() -> None:
    settings = Settings(_env_file=None, supported_locales="UA, ru ,ua")

    assert settings.supported_locales == "ua,ru"
    assert settings.locales == (Locale.UA, Locale.RU)


def test_empty_locales_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supported_locales=" , ")


def test_unknown_locale_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supported_locales="ru,de")


def test_default_locale_must_be_supported() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supported_locales="ua,en", default_locale="ru")


def test_ukrainian_maps_to_bcp47_html_lang() -> None:
    assert Locale.UA.value == "ua"
    assert Locale.UA.html_lang == "uk"
    assert Locale.RU.html_lang == "ru"


def test_safety_and_limit_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.max_question_chars == 500
    assert settings.max_context_tokens == 3500
    assert settings.max_output_tokens == 500
    assert settings.max_body_bytes == 16384
    assert settings.rate_limit_per_minute == 20
    assert settings.llm_temperature == 0.1


def test_invalid_limits_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, max_question_chars=0)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, max_output_tokens=0)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_temperature=3.0)


def test_rerank_top_n_must_not_exceed_retrieve_k() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, retrieve_k=5, rerank_top_n=10)
