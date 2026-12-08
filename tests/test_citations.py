"""Tests for citation parsing, sanitizing and source construction."""

from __future__ import annotations

from wcag_assistant.generation.citations import (
    build_sources,
    extract_citation_numbers,
    validate_answer,
)
from wcag_assistant.i18n.strings import REFUSAL_MESSAGES
from wcag_assistant.schemas import Chunk, Locale, RetrievedChunk, Source


def _source(number: int) -> Source:
    return Source(
        number=number,
        chunk_id=f"1.1.1#normative#{number}",
        sc_id="1.1.1",
        sc_title="Non-text Content",
        level="A",
        section="Normative",
        url="https://www.w3.org/TR/WCAG22/#non-text-content",
        url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html",
    )


def _retrieved(number: int) -> RetrievedChunk:
    return RetrievedChunk(
        chunk=Chunk(
            chunk_id=f"1.1.1#normative#{number}",
            parent_id="1.1.1",
            sc_id="1.1.1",
            sc_title="Non-text Content",
            level="A",
            principle="Perceivable",
            guideline="Text Alternatives",
            section="Normative",
            type="normative",
            url_tr="https://www.w3.org/TR/WCAG22/#non-text-content",
            url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html",
            text="Alt text.",
        )
    )


def test_extracts_unique_numbers_in_order() -> None:
    assert extract_citation_numbers("A [2], B [1], C [2].") == [2, 1]


def test_validates_and_strips_out_of_range_markers() -> None:
    result = validate_answer("A [1], B [2], C [3].", [_source(1), _source(2)])

    assert result.cited_numbers == (1, 2)
    assert result.invalid_numbers == (3,)
    assert result.text == "A [1], B [2], C ."
    assert result.has_valid_citation is True
    assert result.is_valid is True


def test_answer_without_citations_is_invalid() -> None:
    result = validate_answer("Alt text is required.", [_source(1)])

    assert result.has_valid_citation is False
    assert result.invalid_numbers == ()
    assert result.is_valid is False


def test_localized_refusal_is_valid() -> None:
    for message in REFUSAL_MESSAGES.values():
        result = validate_answer(message, [_source(1)])
        assert result.is_refusal is True
        assert result.is_valid is True


def test_duplicate_markers_are_reported_once() -> None:
    result = validate_answer("A [1] and again [1].", [_source(1)])

    assert result.cited_numbers == (1,)
    assert result.is_valid is True


def test_build_sources_numbers_chunks_from_one() -> None:
    sources = build_sources([_retrieved(1), _retrieved(2)])

    assert [source.number for source in sources] == [1, 2]
    assert sources[0].sc_id == "1.1.1"
    assert sources[0].url.endswith("#non-text-content")


def test_build_sources_uses_retrieved_order() -> None:
    sources = build_sources([_retrieved(2), _retrieved(1)])
    assert [source.chunk_id for source in sources] == [
        "1.1.1#normative#2",
        "1.1.1#normative#1",
    ]


def test_refusal_messages_are_defined_for_all_locales() -> None:
    assert set(REFUSAL_MESSAGES) == {Locale.RU, Locale.UA, Locale.EN}
