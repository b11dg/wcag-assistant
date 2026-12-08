"""Tests for the hybrid retrieval pipeline with stub backends."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pytest

from wcag_assistant.retrieval.bm25 import BM25Index
from wcag_assistant.retrieval.pipeline import RetrievalConfig, RetrievalPipeline
from wcag_assistant.retrieval.vector import VectorHit
from wcag_assistant.schemas import Chunk


def _chunk(chunk_id: str, text: str, *, section: str, kind: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        parent_id=chunk_id.split("#")[0],
        sc_id=chunk_id.split("#")[0],
        sc_title="Criterion",
        level="AA",
        principle="Operable",
        guideline="Guideline",
        section=section,
        type=kind,
        url_tr="https://www.w3.org/TR/WCAG22/#criterion",
        url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/criterion.html",
        text=text,
    )


CHUNKS = [
    _chunk(
        "1.1.1#normative#0",
        "Alt text is required for images.",
        section="Normative",
        kind="normative",
    ),
    _chunk(
        "1.1.1#intent#0",
        "Intent: images convey information.",
        section="Intent",
        kind="understanding",
    ),
    _chunk(
        "2.5.8#normative#0",
        "Target size minimum is 24 by 24 CSS pixels.",
        section="Normative",
        kind="normative",
    ),
    _chunk(
        "2.5.8#intent#0",
        "Intent: pointer targets must be large enough.",
        section="Intent",
        kind="understanding",
    ),
]


class FakeVectorStore:
    def __init__(self, order: Sequence[str] | None = None) -> None:
        self._by_id = {chunk.chunk_id: chunk for chunk in CHUNKS}
        self._order = list(order) if order is not None else [chunk.chunk_id for chunk in CHUNKS]
        self.queries: list[str] = []

    def search(self, query: str, k: int = 20) -> Sequence[VectorHit]:
        self.queries.append(query)
        return [
            VectorHit(chunk=self._by_id[chunk_id], score=1.0 / (rank + 1))
            for rank, chunk_id in enumerate(self._order[:k])
        ]

    def get_chunks(self, chunk_ids: Sequence[str]) -> dict[str, Chunk]:
        return {
            chunk_id: self._by_id[chunk_id] for chunk_id in chunk_ids if chunk_id in self._by_id
        }

    def all_chunks(self) -> Sequence[Chunk]:
        return list(CHUNKS)


class FakeReranker:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        self.queries.append(query)
        return [1.0 if "Target" in document else 0.1 for document in documents]


def _bm25(tokens: list[dict[str, Any]] | None = None) -> BM25Index:
    if tokens is None:
        tokens = [
            {"chunk_id": chunk.chunk_id, "tokens": chunk.text.lower().split()} for chunk in CHUNKS
        ]
    return BM25Index(tokens)


def test_hybrid_fusion_keeps_ranks_and_reranks() -> None:
    store = FakeVectorStore(order=["1.1.1#normative#0", "2.5.8#normative#0"])
    reranker = FakeReranker()
    pipeline = RetrievalPipeline(vector_store=store, bm25_index=_bm25(), reranker=reranker)

    results = pipeline.retrieve(
        "minimum target size",
        RetrievalConfig(retrieve_k=10, rerank_top_n=3),
    )

    assert results[0].chunk.sc_id == "2.5.8"
    assert results[0].rerank_score == 1.0
    assert results[0].vector_rank is not None
    assert results[0].bm25_rank is not None
    assert reranker.queries == ["minimum target size"]


def test_sc_number_forces_normative_and_intent_chunks() -> None:
    store = FakeVectorStore(order=["1.1.1#normative#0"])
    tokens = [
        {"chunk_id": "1.1.1#normative#0", "tokens": ["alt", "text"]},
        {"chunk_id": "2.5.8#normative#0", "tokens": ["target", "size"]},
        {"chunk_id": "2.5.8#intent#0", "tokens": ["pointer", "large"]},
    ]
    pipeline = RetrievalPipeline(vector_store=store, bm25_index=BM25Index(tokens))

    results = pipeline.retrieve(
        "Explain 2.5.8",
        RetrievalConfig(retrieve_k=10, rerank_top_n=5, use_rerank=False),
    )
    result_ids = [result.chunk.chunk_id for result in results]

    assert result_ids[:2] == ["2.5.8#normative#0", "2.5.8#intent#0"]


def test_vector_only_configuration_does_not_call_bm25() -> None:
    store = FakeVectorStore(order=["2.5.8#normative#0", "1.1.1#normative#0"])
    pipeline = RetrievalPipeline(vector_store=store, bm25_index=BM25Index([]))

    results = pipeline.retrieve(
        "target size",
        RetrievalConfig(
            use_bm25=False,
            use_fusion=False,
            use_rerank=False,
            retrieve_k=2,
            rerank_top_n=2,
        ),
    )

    assert [result.chunk.chunk_id for result in results] == [
        "2.5.8#normative#0",
        "1.1.1#normative#0",
    ]


def test_ukrainian_question_uses_translation_for_bm25() -> None:
    store = FakeVectorStore(order=[])
    pipeline = RetrievalPipeline(
        vector_store=store,
        bm25_index=_bm25(),
        translator=lambda text: "target size",
    )

    results = pipeline.retrieve(
        "Який розмір області дотику?",
        RetrievalConfig(retrieve_k=10, rerank_top_n=5, use_rerank=False),
    )

    assert results[0].chunk.sc_id == "2.5.8"
    assert store.queries == ["Який розмір області дотику?"]


def test_reranker_is_required_when_enabled() -> None:
    pipeline = RetrievalPipeline(vector_store=FakeVectorStore(), bm25_index=_bm25())

    with pytest.raises(ValueError, match="reranker"):
        pipeline.retrieve("target size", RetrievalConfig(use_rerank=True))


def test_config_rejects_ambiguous_or_invalid_settings() -> None:
    with pytest.raises(ValueError):
        RetrievalConfig(use_vector=False, use_bm25=False)
    with pytest.raises(ValueError):
        RetrievalConfig(use_fusion=False)
    with pytest.raises(ValueError):
        RetrievalConfig(retrieve_k=5, rerank_top_n=10)


def test_untranslated_ukrainian_question_skips_english_reranker() -> None:
    reranker = FakeReranker()
    pipeline = RetrievalPipeline(
        vector_store=FakeVectorStore(order=["2.5.8#normative#0"]),
        bm25_index=BM25Index([]),
        reranker=reranker,
    )

    results = pipeline.retrieve(
        "Який розмір області дотику?",
        RetrievalConfig(retrieve_k=5, rerank_top_n=3),
    )

    assert reranker.queries == []
    assert results[0].chunk.chunk_id == "2.5.8#normative#0"
    assert results[0].rerank_score is None
