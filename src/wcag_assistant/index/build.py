"""Build the LanceDB vector index and the BM25 token corpus.

Reads ``data/processed/chunks.jsonl``, embeds every chunk in batches and writes
an idempotent LanceDB table. The tokenized corpus is written next to the
database (``data/index/bm25_tokens.json``) so M3 can rebuild BM25 without
re-tokenizing 783 chunks on every startup.

Run with ``python -m wcag_assistant.index.build`` or ``make index``.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from wcag_assistant.config import get_settings
from wcag_assistant.index.embedder import Embedder, FastEmbedEmbedder
from wcag_assistant.retrieval.tokenizer import build_token_corpus
from wcag_assistant.schemas import Chunk

INDEX_TABLE = "chunks"
DEFAULT_CHUNKS = Path("data/processed/chunks.jsonl")
DEFAULT_INDEX_DIR = Path("data/index/lancedb")
DEFAULT_BATCH_SIZE = 32


def load_chunks(path: Path | str = DEFAULT_CHUNKS) -> list[Chunk]:
    """Read the JSON Lines corpus produced by the ingest stage."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"chunk file not found: {source}; run `make ingest` first")

    chunks: list[Chunk] = []
    with source.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                chunks.append(Chunk.model_validate_json(line))
    if not chunks:
        raise ValueError(f"chunk file is empty: {source}")
    return chunks


def _chunk_schema(dimension: int) -> type:
    """Create a ``LanceModel`` whose vector field has the model's dimension."""
    from lancedb.pydantic import LanceModel, Vector

    return type(
        "ChunkRecord",
        (LanceModel,),
        {
            "__annotations__": {
                "chunk_id": str,
                "parent_id": str,
                "sc_id": str,
                "sc_title": str,
                "level": str,
                "principle": str,
                "guideline": str,
                "section": str,
                "type": str,
                "url_tr": str,
                "url_understanding": str,
                "text": str,
                "vector": Vector(dimension),
            },
        },
    )


def _embed_all(chunks: list[Chunk], embedder: Embedder, batch_size: int) -> list[list[float]]:
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), batch_size):
        batch = [chunk.text for chunk in chunks[start : start + batch_size]]
        vectors.extend(embedder.embed_documents(batch))
    return vectors


def _directory_size(path: Path) -> int:
    return sum(entry.stat().st_size for entry in path.rglob("*") if entry.is_file())


def build_index(
    *,
    chunks_path: Path | str = DEFAULT_CHUNKS,
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embedder: Embedder | None = None,
    model_name: str | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> dict[str, Any]:
    """Embed chunks and (re)write the LanceDB table; returns build statistics."""
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")

    import lancedb

    started = time.perf_counter()
    chunks = load_chunks(chunks_path)

    if embedder is None:
        embedder = FastEmbedEmbedder(model_name or get_settings().embed_model)

    embedding_started = time.perf_counter()
    vectors = _embed_all(chunks, embedder, batch_size)
    embedding_seconds = time.perf_counter() - embedding_started

    if len(vectors) != len(chunks):
        raise RuntimeError(f"embedder returned {len(vectors)} vectors for {len(chunks)} chunks")
    dimension = len(vectors[0])
    if dimension == 0 or any(len(vector) != dimension for vector in vectors):
        raise RuntimeError("embedder returned vectors with inconsistent dimensions")

    schema = _chunk_schema(dimension)
    records = [
        schema(**chunk.model_dump(), vector=vector).model_dump()
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]

    index_path = Path(index_dir)
    index_path.mkdir(parents=True, exist_ok=True)
    database = lancedb.connect(index_path)
    table = database.create_table(INDEX_TABLE, data=records, mode="overwrite")

    artifact_dir = index_path.parent
    tokens_path = artifact_dir / "bm25_tokens.json"
    tokens_path.write_text(
        json.dumps(build_token_corpus(chunks), ensure_ascii=False),
        encoding="utf-8",
    )

    stats: dict[str, Any] = {
        "chunks": len(chunks),
        "vectors": len(vectors),
        "vector_dim": dimension,
        "embed_model": getattr(embedder, "model_name", None),
        "table_rows": table.count_rows(),
        "index_dir": str(index_path),
        "index_size_mb": round(_directory_size(index_path) / (1024 * 1024), 2),
        "bm25_tokens": str(tokens_path),
        "embedding_seconds": round(embedding_seconds, 2),
        "total_seconds": round(time.perf_counter() - started, 2),
    }

    meta_path = artifact_dir / "index_meta.json"
    meta_path.write_text(
        json.dumps(
            {
                "table": INDEX_TABLE,
                "chunks": len(chunks),
                "vector_dim": dimension,
                "embed_model": stats["embed_model"],
                "batch_size": batch_size,
                "tokenizer": "unicode-word-v1",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    stats["meta"] = str(meta_path)
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the LanceDB + BM25 index")
    parser.add_argument("--chunks", default=str(DEFAULT_CHUNKS))
    parser.add_argument("--index-dir", default=str(DEFAULT_INDEX_DIR))
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--model", default=None, help="override EMBED_MODEL")
    args = parser.parse_args()

    stats = build_index(
        chunks_path=args.chunks,
        index_dir=args.index_dir,
        model_name=args.model,
        batch_size=args.batch_size,
    )
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
