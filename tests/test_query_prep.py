"""Tests for language detection, SC extraction and translation caching."""

from __future__ import annotations

from wcag_assistant.i18n.detection import detect_language
from wcag_assistant.retrieval.query_prep import (
    TranslationCache,
    extract_sc_numbers,
    prepare_query,
)
from wcag_assistant.schemas import Locale


def test_detects_ukrainian_russian_and_english() -> None:
    assert detect_language("Який мінімальний розмір області дотику?") is Locale.UA
    assert detect_language("Какой минимальный размер области нажатия?") is Locale.RU
    assert detect_language("What is the minimum target size?") is Locale.EN


def test_extracts_sc_numbers() -> None:
    assert extract_sc_numbers("Does 4.1.2 apply together with 1.4.10?") == ["4.1.2", "1.4.10"]
    assert extract_sc_numbers("Version 14.1.2 is not a criterion") == []


def test_unknown_sc_numbers_are_filtered_out() -> None:
    prepared = prepare_query(
        "Compare 4.1.1 and 2.5.8",
        known_sc_ids={"2.5.8", "1.1.1"},
    )

    assert prepared.sc_ids == ("2.5.8",)


def test_translation_runs_only_for_non_english_questions() -> None:
    calls: list[str] = []

    def translate(text: str) -> str:
        calls.append(text)
        return "minimum touch target size"

    ukrainian = prepare_query("Який розмір області дотику?", translator=translate)
    english = prepare_query("What is the target size?", translator=translate)

    assert ukrainian.bm25_query == "minimum touch target size"
    assert english.bm25_query == "What is the target size?"
    assert calls == ["Який розмір області дотику?"]
    assert ukrainian.original == "Який розмір області дотику?"


def test_translation_can_be_disabled() -> None:
    prepared = prepare_query(
        "Який розмір області дотику?",
        translator=lambda text: "translated",
        enable_translation=False,
    )

    assert prepared.bm25_query == "Який розмір області дотику?"


def test_translation_cache_reuses_results() -> None:
    calls: list[str] = []

    def translate(text: str) -> str:
        calls.append(text)
        return f"en:{text}"

    cache = TranslationCache(translate, maxsize=2)

    assert cache("раз") == "en:раз"
    assert cache("раз") == "en:раз"
    assert calls == ["раз"]
    assert cache.hits == 1
    assert cache.misses == 1


def test_translation_cache_evicts_least_recently_used() -> None:
    cache = TranslationCache(lambda text: text.upper(), maxsize=2)

    cache("a")
    cache("b")
    cache("a")
    cache("c")
    misses_before = cache.misses

    assert cache("b") == "B"
    assert cache.misses == misses_before + 1
