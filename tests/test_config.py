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

    assert settings.locales == (Locale.RU, Locale.UK, Locale.EN)
    assert settings.default_locale is Locale.RU
    assert settings.embed_model == "intfloat/multilingual-e5-small"
    assert settings.enable_query_translation is True
    assert settings.retrieve_k == 20
    assert settings.rerank_top_n == 5


def test_locales_are_normalized_and_deduplicated() -> None:
    settings = Settings(_env_file=None, supported_locales="UK, ru ,uk")

    assert settings.supported_locales == "uk,ru"
    assert settings.locales == (Locale.UK, Locale.RU)


def test_empty_locales_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supported_locales=" , ")


def test_unknown_locale_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supported_locales="ru,de")


def test_default_locale_must_be_supported() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, supported_locales="uk,en", default_locale="ru")


def test_rerank_top_n_must_not_exceed_retrieve_k() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, retrieve_k=5, rerank_top_n=10)
