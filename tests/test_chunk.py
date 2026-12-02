"""Tests for structural chunking and chunk metadata."""

from __future__ import annotations

from pathlib import Path

from wcag_assistant.ingest.chunk import (
    ChunkingConfig,
    approx_tokens,
    build_chunks,
    split_text,
)
from wcag_assistant.ingest.parse_understanding import parse_understanding
from wcag_assistant.ingest.parse_wcag import load_wcag, parse_criteria
from wcag_assistant.schemas import UnderstandingSection

FIXTURES = Path(__file__).parent / "fixtures"


def _build(max_tokens: int = 400) -> list:
    criteria = parse_criteria(load_wcag(FIXTURES / "wcag_sample.json"))
    sections = parse_understanding(
        (FIXTURES / "understanding_sample.html").read_text(encoding="utf-8")
    )
    return build_chunks(
        criteria,
        {"1.1.1": sections},
        ChunkingConfig(max_tokens=max_tokens),
    )


def test_chunks_have_metadata_and_self_describing_prefix() -> None:
    chunks = _build()

    assert chunks
    for chunk in chunks:
        assert chunk.text.strip()
        assert chunk.level in {"A", "AA", "AAA"}
        assert chunk.url_tr.startswith("https://www.w3.org/TR/WCAG22/#")
        assert chunk.url_understanding.startswith("https://www.w3.org/WAI/WCAG22/Understanding/")
        assert chunk.text.startswith(f"{chunk.sc_id} ")

    ids = [chunk.chunk_id for chunk in chunks]
    assert len(ids) == len(set(ids))


def test_normative_and_understanding_chunks_are_separate() -> None:
    chunks = _build()

    normative = next(
        chunk for chunk in chunks if chunk.type == "normative" and chunk.sc_id == "1.1.1"
    )
    assert normative.parent_id == "1.1.1"
    assert normative.section == "Normative"

    intent = next(chunk for chunk in chunks if chunk.chunk_id.startswith("1.1.1#intent"))
    assert intent.parent_id == "1.1.1#intent"
    assert intent.section == "Intent"
    assert intent.type == "understanding"


def test_long_section_is_split_and_prefix_is_repeated() -> None:
    long_text = "\n\n".join(["Sentence about accessibility. " * 20 for _ in range(4)])
    section = UnderstandingSection(section="intent", heading="Intent", text=long_text)
    criteria = parse_criteria(load_wcag(FIXTURES / "wcag_sample.json"))

    chunks = build_chunks(
        criteria,
        {"1.1.1": [section]},
        ChunkingConfig(max_tokens=40),
    )
    intent_chunks = [chunk for chunk in chunks if chunk.chunk_id.startswith("1.1.1#intent")]

    assert len(intent_chunks) > 1
    for chunk in intent_chunks:
        assert chunk.text.startswith("1.1.1 Non-text Content (A) / Intent")
        assert approx_tokens(chunk.text) <= 80


def test_split_text_handles_empty_input() -> None:
    assert split_text("   \n\n  ", ChunkingConfig()) == []
