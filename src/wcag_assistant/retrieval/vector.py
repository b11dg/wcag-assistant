"""Dense retrieval from the LanceDB index.

Vectors are compared with cosine distance; ``score = 1 - distance`` is only
used for ordering and diagnostics, not as a calibrated relevance threshold
(that is M5's job).
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

from wcag_assistant.index.build import INDEX_TABLE
from wcag_assistant.index.embedder import Embedder
from wcag_assistant.schemas import Chunk

DEFAULT_DB_PATH = Path("data/index/lancedb")


@dataclass(frozen=True)
class VectorHit:
    """A dense-retrieval hit with the chunk metadata attached."""

    chunk: Chunk
    score: float


class LanceVectorStore:
    """Read-only view of the LanceDB table built by ``make index``."""

    def __init__(
        self,
        db_path: Path | str = DEFAULT_DB_PATH,
        *,
        embedder: Embedder,
        table_name: str = INDEX_TABLE,
    ) -> None:
        import lancedb

        path = Path(db_path)
        if not path.exists():
            raise FileNotFoundError(f"vector index not found: {path}; run `make index` first")

        self._embedder = embedder
        self._database = lancedb.connect(path)
        self._table = self._database.open_table(table_name)
        self._chunks: dict[str, Chunk] | None = None

    def _load_chunks(self) -> dict[str, Chunk]:
        if self._chunks is None:
            rows = self._table.to_arrow().to_pylist()
            self._chunks = {row["chunk_id"]: Chunk.model_validate(row) for row in rows}
        return self._chunks

    def all_chunks(self) -> list[Chunk]:
        return list(self._load_chunks().values())

    def get_chunks(self, chunk_ids: Collection[str]) -> dict[str, Chunk]:
        chunks = self._load_chunks()
        return {chunk_id: chunks[chunk_id] for chunk_id in chunk_ids if chunk_id in chunks}

    def search(self, query: str, k: int = 20) -> list[VectorHit]:
        if k <= 0:
            raise ValueError("k must be positive")
        if not query.strip():
            return []

        rows: Sequence[dict] = (
            self._table.search(self._embedder.embed_query(query))
            .metric("cosine")
            .limit(k)
            .to_list()
        )
        return [
            VectorHit(
                chunk=Chunk.model_validate(row),
                score=1.0 - float(row.get("_distance", 0.0)),
            )
            for row in rows
        ]
