"""Tests for the in-memory BM25 index."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from wcag_assistant.retrieval.bm25 import BM25Index

TOKENS = [
    {"chunk_id": "1.1.1#normative#0", "tokens": ["alt", "text", "required", "image"]},
    {"chunk_id": "2.5.8#normative#0", "tokens": ["target", "size", "minimum", "4.1.2"]},
    {"chunk_id": "4.1.2#normative#0", "tokens": ["aria-live", "role=dialog", "name"]},
]


def test_matches_technical_tokens() -> None:
    index = BM25Index(TOKENS)

    hits = index.search("Does 4.1.2 apply to aria-live?", k=5)

    assert hits
    assert hits[0].chunk_id == "4.1.2#normative#0"


def test_respects_k_and_positive_scores() -> None:
    index = BM25Index(TOKENS)

    hits = index.search("minimum target size", k=1)

    assert len(hits) == 1
    assert hits[0].chunk_id == "2.5.8#normative#0"
    assert hits[0].score > 0


def test_empty_query_returns_no_hits() -> None:
    assert BM25Index(TOKENS).search("   ", k=5) == []


def test_empty_corpus_returns_no_hits() -> None:
    assert BM25Index([]).search("alt", k=5) == []


def test_loads_token_corpus_from_json(tmp_path: Path) -> None:
    path = tmp_path / "bm25_tokens.json"
    path.write_text(json.dumps(TOKENS), encoding="utf-8")

    index = BM25Index.from_json(path)

    assert index.size == 3
    assert index.search("aria-live", k=1)[0].chunk_id == "4.1.2#normative#0"


def test_missing_token_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        BM25Index.from_json(tmp_path / "missing.json")
