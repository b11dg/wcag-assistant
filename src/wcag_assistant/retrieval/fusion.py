"""Reciprocal Rank Fusion.

RRF combines rankings without needing comparable scores:

``score(d) = sum(1 / (k + rank_i(d)))``

with ``k = 60`` as in the original Cormack et al. recipe. A document returned
by only one ranker still gets a nonzero score, which is why RRF is a good fit
for fusing dense and lexical retrieval.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from wcag_assistant.schemas import RetrievedChunk

DEFAULT_RRF_K = 60


def rrf(
    rankings: Sequence[Sequence[str]],
    *,
    k: int = DEFAULT_RRF_K,
) -> list[tuple[str, float]]:
    """Fuse ranked lists of document ids into ``(id, score)`` pairs.

    Ties are broken by id so results are deterministic across runs.
    """
    if k <= 0:
        raise ValueError("k must be positive")

    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, document_id in enumerate(ranking, start=1):
            scores[document_id] += 1.0 / (k + rank)

    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def fuse_vector_and_bm25(
    vector_ids: Sequence[str],
    bm25_ids: Sequence[str],
    *,
    k: int = DEFAULT_RRF_K,
) -> list[tuple[str, float]]:
    """Convenience wrapper for the two production rankers."""
    return rrf([vector_ids, bm25_ids], k=k)


def fuse_hits(
    vector_hits: Sequence[RetrievedChunk],
    bm25_hits: Sequence[RetrievedChunk],
    *,
    k: int = DEFAULT_RRF_K,
) -> list[RetrievedChunk]:
    """Fuse already-materialized hits, preserving per-stage ranks."""
    by_id: dict[str, RetrievedChunk] = {}
    for hit in [*vector_hits, *bm25_hits]:
        by_id.setdefault(hit.chunk.chunk_id, hit)

    fused = rrf(
        [
            [hit.chunk.chunk_id for hit in vector_hits],
            [hit.chunk.chunk_id for hit in bm25_hits],
        ],
        k=k,
    )
    return [
        by_id[document_id].model_copy(update={"fused_score": score})
        for document_id, score in fused
        if document_id in by_id
    ]
