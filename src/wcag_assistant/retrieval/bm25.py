"""BM25 lexical retrieval over the tokenized corpus written in M2.

The corpus is tiny (783 chunks), so an in-memory ``BM25Okapi`` built from
``data/index/bm25_tokens.json`` on startup is both simple and fast. Scores are
filtered to positive values: a zero means the query shares no terms with the
document, and such candidates add noise to fusion.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wcag_assistant.retrieval.tokenizer import tokenize

DEFAULT_BM25_TOKENS = Path("data/index/bm25_tokens.json")


@dataclass(frozen=True)
class BM25Hit:
    """One lexical hit; chunk metadata is resolved by the pipeline."""

    chunk_id: str
    score: float


class BM25Index:
    """In-memory BM25 index built from ``bm25_tokens.json``."""

    def __init__(
        self,
        token_corpus: list[dict[str, Any]],
        *,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> None:
        from rank_bm25 import BM25Okapi

        self._chunk_ids = [str(entry["chunk_id"]) for entry in token_corpus]
        documents = [list(entry["tokens"]) for entry in token_corpus]
        self._bm25 = BM25Okapi(documents, k1=k1, b=b) if documents else None

    @classmethod
    def from_json(
        cls,
        path: Path | str = DEFAULT_BM25_TOKENS,
        *,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> BM25Index:
        source = Path(path)
        if not source.exists():
            raise FileNotFoundError(f"BM25 tokens not found: {source}; run `make index` first")
        return cls(json.loads(source.read_text(encoding="utf-8")), k1=k1, b=b)

    @property
    def size(self) -> int:
        return len(self._chunk_ids)

    def search(self, query: str, k: int = 20) -> list[BM25Hit]:
        """Return the top-``k`` positive-scoring chunks for ``query``."""
        if k <= 0:
            raise ValueError("k must be positive")
        if self._bm25 is None:
            return []

        tokens = tokenize(query)
        if not tokens:
            return []

        scores = self._bm25.get_scores(tokens)
        ranked = sorted(
            enumerate(scores),
            key=lambda item: (-float(item[1]), self._chunk_ids[item[0]]),
        )
        hits = [
            BM25Hit(chunk_id=self._chunk_ids[index], score=float(score))
            for index, score in ranked
            if float(score) > 0.0
        ]
        return hits[:k]
