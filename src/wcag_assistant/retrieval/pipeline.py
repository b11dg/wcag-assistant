"""End-to-end retrieval pipeline.

Vector ranking + BM25 ranking -> RRF fusion -> optional reranking. The same
class runs every ablation configuration in M5 through ``RetrievalConfig``; the
flags are explicit so a report can name exactly what was enabled.

SC numbers mentioned in the question are a hard filter: the normative chunk and
the Intent chunks for that criterion are forced into the candidate pool even if
both rankers missed them.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Protocol, runtime_checkable

from wcag_assistant.config import Settings, get_settings
from wcag_assistant.retrieval.bm25 import BM25Index
from wcag_assistant.retrieval.fusion import DEFAULT_RRF_K, rrf
from wcag_assistant.retrieval.query_prep import TranslationCache, prepare_query
from wcag_assistant.retrieval.rerank import Reranker
from wcag_assistant.retrieval.vector import VectorHit
from wcag_assistant.schemas import Chunk, RetrievedChunk
from wcag_assistant.tracing import NullTracer, Tracer


@runtime_checkable
class Retriever(Protocol):
    """Anything that returns ranked chunks for a question."""

    def retrieve(
        self, question: str, config: RetrievalConfig | None = None
    ) -> list[RetrievedChunk]: ...


@runtime_checkable
class VectorStore(Protocol):
    """The subset of :class:`LanceVectorStore` the pipeline needs."""

    def search(self, query: str, k: int = 20) -> Sequence[VectorHit]: ...

    def get_chunks(self, chunk_ids: Collection[str]) -> dict[str, Chunk]: ...

    def all_chunks(self) -> Sequence[Chunk]: ...


@dataclass(frozen=True)
class RetrievalConfig:
    """Toggles for one retrieval configuration (used by M5 ablations)."""

    use_vector: bool = True
    use_bm25: bool = True
    use_fusion: bool = True
    use_rerank: bool = True
    use_translation: bool = True
    use_rewrite: bool = False
    parent_expansion: bool = False
    retrieve_k: int = 20
    rerank_top_n: int = 5
    rrf_k: int = DEFAULT_RRF_K

    def __post_init__(self) -> None:
        if not self.use_vector and not self.use_bm25:
            raise ValueError("at least one of use_vector/use_bm25 must be enabled")
        if self.use_vector and self.use_bm25 and not self.use_fusion:
            raise ValueError("use_fusion=False is only valid with a single ranker")
        if self.retrieve_k <= 0 or self.rerank_top_n <= 0:
            raise ValueError("retrieve_k and rerank_top_n must be positive")
        if self.rerank_top_n > self.retrieve_k:
            raise ValueError("rerank_top_n must not exceed retrieve_k")
        if self.rrf_k <= 0:
            raise ValueError("rrf_k must be positive")

    @classmethod
    def from_settings(cls, settings: Settings) -> RetrievalConfig:
        return cls(
            use_translation=settings.enable_query_translation,
            use_rewrite=settings.enable_query_rewrite,
            retrieve_k=settings.retrieve_k,
            rerank_top_n=settings.rerank_top_n,
        )


class RetrievalPipeline:
    """Hybrid retrieval over a vector store and a BM25 index."""

    def __init__(
        self,
        *,
        vector_store: VectorStore,
        bm25_index: BM25Index,
        reranker: Reranker | None = None,
        translator: Callable[[str], str] | None = None,
        rewriter: Callable[[str], str] | None = None,
        tracer: Tracer | None = None,
    ) -> None:
        self._vector_store = vector_store
        self._tracer = tracer or NullTracer()
        self._bm25 = bm25_index
        self._reranker = reranker
        self._rewriter = rewriter
        self._translator = TranslationCache(translator) if translator is not None else None

        self._chunks_by_id: dict[str, Chunk] = {
            chunk.chunk_id: chunk for chunk in vector_store.all_chunks()
        }
        self._chunks_by_sc: dict[str, list[Chunk]] = defaultdict(list)
        self._chunks_by_parent: dict[str, list[Chunk]] = defaultdict(list)
        for chunk in self._chunks_by_id.values():
            self._chunks_by_sc[chunk.sc_id].append(chunk)
            self._chunks_by_parent[chunk.parent_id].append(chunk)

    def chunks_for_sc(self, sc_id: str) -> list[Chunk]:
        """Return all indexed chunks for a success criterion (API deeplinks)."""
        return list(self._chunks_by_sc.get(sc_id, []))

    def retrieve(
        self,
        question: str,
        config: RetrievalConfig | None = None,
    ) -> list[RetrievedChunk]:
        config = config or RetrievalConfig()
        metadata = {
            "use_vector": config.use_vector,
            "use_bm25": config.use_bm25,
            "use_rerank": config.use_rerank,
            "use_rewrite": config.use_rewrite,
            "parent_expansion": config.parent_expansion,
        }
        with self._tracer.span(
            "retrieve",
            input={"question_length": len(question)},
            metadata=metadata,
        ) as span:
            results = self._retrieve(question, config)
            if span is not None:
                span.update(
                    output={
                        "chunks": [
                            {
                                "chunk_id": item.chunk.chunk_id,
                                "sc_id": item.chunk.sc_id,
                                "rerank_score": item.rerank_score,
                            }
                            for item in results
                        ]
                    }
                )
            return results

    def _retrieve(
        self,
        question: str,
        config: RetrievalConfig,
    ) -> list[RetrievedChunk]:
        if config.use_rerank and self._reranker is None:
            raise ValueError("use_rerank=True but no reranker was provided")

        search_query = question
        if config.use_rewrite and self._rewriter is not None:
            search_query = self._rewriter(question)

        prepared = prepare_query(
            search_query,
            translator=self._translator if config.use_translation else None,
            enable_translation=config.use_translation,
            known_sc_ids=self._chunks_by_sc.keys(),
        )

        vector_hits = (
            list(self._vector_store.search(search_query, config.retrieve_k))
            if config.use_vector
            else []
        )
        bm25_hits = (
            self._bm25.search(prepared.bm25_query, config.retrieve_k) if config.use_bm25 else []
        )

        vector_ranks = {hit.chunk.chunk_id: rank for rank, hit in enumerate(vector_hits, start=1)}
        bm25_ranks = {hit.chunk_id: rank for rank, hit in enumerate(bm25_hits, start=1)}
        chunks = {hit.chunk.chunk_id: hit.chunk for hit in vector_hits}
        chunks.update(self._chunks_by_id)

        if config.use_vector and config.use_bm25:
            fused = rrf(
                [
                    [hit.chunk.chunk_id for hit in vector_hits],
                    [hit.chunk_id for hit in bm25_hits],
                ],
                k=config.rrf_k,
            )
        elif config.use_vector:
            fused = [(hit.chunk.chunk_id, hit.score) for hit in vector_hits]
        else:
            fused = [(hit.chunk_id, hit.score) for hit in bm25_hits]

        candidates: list[RetrievedChunk] = [
            RetrievedChunk(
                chunk=chunks[chunk_id],
                vector_rank=vector_ranks.get(chunk_id),
                bm25_rank=bm25_ranks.get(chunk_id),
                fused_score=score,
            )
            for chunk_id, score in fused
            if chunk_id in chunks
        ]

        pool = self._include_forced_chunks(candidates, prepared.sc_ids, config.retrieve_k)

        # Flashrank's default cross-encoder is English-only. Reranking a
        # RU/UA question that was never translated produces meaningless
        # scores, so keep the fused order in that case.
        if config.use_rerank and prepared.rerank_query_is_english:
            assert self._reranker is not None
            documents = [candidate.chunk.text for candidate in pool]
            with self._tracer.span(
                "rerank",
                input={"query_length": len(prepared.bm25_query), "documents": len(documents)},
            ) as span:
                scores = self._reranker.rerank(prepared.bm25_query, documents)
                pool = [
                    candidate.model_copy(update={"rerank_score": float(score)})
                    for candidate, score in zip(pool, scores, strict=True)
                ]
                pool.sort(
                    key=lambda candidate: (
                        -(candidate.rerank_score or 0.0),
                        -candidate.fused_score,
                        candidate.chunk.chunk_id,
                    )
                )
                if span is not None:
                    span.update(
                        output={
                            "top_chunk_ids": [
                                candidate.chunk.chunk_id
                                for candidate in pool[: config.rerank_top_n]
                            ],
                            "scores": [round(float(score), 4) for score in scores],
                        }
                    )

        if config.parent_expansion:
            pool = self._expand_parents(pool, config.retrieve_k)

        return pool[: config.rerank_top_n]

    def _expand_parents(
        self,
        results: Sequence[RetrievedChunk],
        limit: int,
    ) -> list[RetrievedChunk]:
        expanded: list[RetrievedChunk] = []
        seen: set[str] = set()
        for result in results:
            siblings = self._chunks_by_parent.get(result.chunk.parent_id, [result.chunk])
            for chunk in siblings:
                if chunk.chunk_id in seen:
                    continue
                seen.add(chunk.chunk_id)
                expanded.append(
                    result.model_copy(update={"chunk": chunk})
                    if chunk.chunk_id == result.chunk.chunk_id
                    else RetrievedChunk(
                        chunk=chunk,
                        vector_rank=result.vector_rank,
                        bm25_rank=result.bm25_rank,
                        fused_score=result.fused_score,
                        rerank_score=result.rerank_score,
                    )
                )
        return expanded[:limit]

    def _include_forced_chunks(
        self,
        candidates: list[RetrievedChunk],
        sc_ids: Sequence[str],
        limit: int,
    ) -> list[RetrievedChunk]:
        forced = self._forced_chunks(sc_ids)
        forced_ids = {chunk.chunk_id for chunk in forced}
        present = {candidate.chunk.chunk_id for candidate in candidates}

        missing = [RetrievedChunk(chunk=chunk) for chunk in forced if chunk.chunk_id not in present]
        remaining = [
            candidate for candidate in candidates if candidate.chunk.chunk_id not in forced_ids
        ]
        return (missing + remaining)[:limit]

    def _forced_chunks(self, sc_ids: Iterable[str]) -> list[Chunk]:
        forced: list[Chunk] = []
        for sc_id in sc_ids:
            for chunk in self._chunks_by_sc.get(sc_id, []):
                is_normative = chunk.type == "normative"
                is_intent = chunk.type == "understanding" and chunk.section == "Intent"
                if is_normative or is_intent:
                    forced.append(chunk)
        return forced


def build_default_pipeline(
    settings: Settings | None = None,
    *,
    tracer: Tracer | None = None,
) -> RetrievalPipeline:
    """Wire the production backends from settings and the built index."""
    from wcag_assistant.index.embedder import FastEmbedEmbedder
    from wcag_assistant.retrieval.rerank import FlashrankReranker
    from wcag_assistant.retrieval.vector import LanceVectorStore

    settings = settings or get_settings()
    embedder = FastEmbedEmbedder(settings.embed_model)
    return RetrievalPipeline(
        vector_store=LanceVectorStore(embedder=embedder),
        bm25_index=BM25Index.from_json(),
        reranker=FlashrankReranker(settings.rerank_model),
        tracer=tracer,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run hybrid retrieval for one question")
    parser.add_argument("question")
    parser.add_argument("--top-n", type=int, default=None)
    args = parser.parse_args()

    settings = get_settings()
    config = RetrievalConfig.from_settings(settings)
    if args.top_n is not None:
        config = replace(config, rerank_top_n=args.top_n)

    results = build_default_pipeline(settings).retrieve(args.question, config)
    print(
        json.dumps(
            [
                {
                    "chunk_id": result.chunk.chunk_id,
                    "sc_id": result.chunk.sc_id,
                    "section": result.chunk.section,
                    "vector_rank": result.vector_rank,
                    "bm25_rank": result.bm25_rank,
                    "fused_score": round(result.fused_score, 4),
                    "rerank_score": (
                        round(result.rerank_score, 4) if result.rerank_score is not None else None
                    ),
                }
                for result in results
            ],
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
