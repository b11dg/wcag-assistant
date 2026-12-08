"""Tests for the BM25 tokenizer and token-corpus serialization."""

from __future__ import annotations

from wcag_assistant.retrieval.tokenizer import build_token_corpus, tokenize
from wcag_assistant.schemas import Chunk


def test_keeps_wcag_numbers_and_technical_tokens() -> None:
    assert tokenize("Does 4.1.2 apply to aria-live? role=dialog ALT") == [
        "does",
        "4.1.2",
        "apply",
        "to",
        "aria-live",
        "role=dialog",
        "alt",
    ]


def test_keeps_multilevel_wcag_numbers() -> None:
    assert tokenize("See 1.4.10 and 2.5.8.") == ["see", "1.4.10", "and", "2.5.8"]


def test_lowercases_and_keeps_cyrillic_words() -> None:
    assert tokenize("Який розмір області дотику?") == [
        "який",
        "розмір",
        "області",
        "дотику",
    ]


def test_splits_on_sentence_punctuation_but_not_inside_tokens() -> None:
    assert tokenize("Non-text content: alt! Next.") == [
        "non-text",
        "content",
        "alt",
        "next",
    ]


def test_build_token_corpus_keeps_chunk_order_and_ids() -> None:
    chunks = [
        Chunk(
            chunk_id="1.1.1#normative#0",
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
            text="1.1.1 Non-text Content (A) / Normative text\n\nAlt text is required.",
        )
    ]

    corpus = build_token_corpus(chunks)

    assert [entry["chunk_id"] for entry in corpus] == ["1.1.1#normative#0"]
    assert corpus[0]["tokens"][:3] == ["1.1.1", "non-text", "content"]
