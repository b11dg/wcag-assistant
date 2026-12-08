"""Tests for the embedder wrapper and the LanceDB index builder."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from wcag_assistant.index.build import build_index, load_chunks
from wcag_assistant.index.embedder import FastEmbedEmbedder
from wcag_assistant.schemas import Chunk


class FakeTextEmbedding:
    """Stands in for ``fastembed.TextEmbedding`` without ONNX."""

    embedding_size = 4

    def __init__(self) -> None:
        self.seen: list[str] = []

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.seen.extend(texts)
        return [[float(len(text))] * self.embedding_size for text in texts]


class FakeEmbedder:
    """Deterministic embedder used to exercise the index writer."""

    model_name = "fake-embedder"
    dimension = 8

    def __init__(self) -> None:
        self.batches: list[list[str]] = []

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        self.batches.append(list(texts))
        return [[float(index + 1)] * self.dimension for index, _ in enumerate(texts)]

    def embed_query(self, text: str) -> list[float]:
        return [1.0] * self.dimension


def _chunk(chunk_id: str, text: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        parent_id=chunk_id.split("#")[0],
        sc_id="1.1.1",
        sc_title="Non-text Content",
        level="A",
        principle="Perceivable",
        guideline="Text Alternatives",
        section="Normative",
        type="normative",
        url_tr="https://www.w3.org/TR/WCAG22/#non-text-content",
        url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html",
        text=text,
    )


def test_e5_prefixes_are_applied_inside_the_embedder() -> None:
    backend = FakeTextEmbedding()
    embedder = FastEmbedEmbedder(
        "intfloat/multilingual-e5-small",
        text_embedding=backend,
    )

    documents = embedder.embed_documents(["alt text", "non-text content"])
    query = embedder.embed_query("alt")

    assert backend.seen == [
        "passage: alt text",
        "passage: non-text content",
        "query: alt",
    ]
    assert len(documents) == 2
    assert len(query) == backend.embedding_size
    assert embedder.dimension == backend.embedding_size


def test_models_without_instructions_are_not_prefixed() -> None:
    backend = FakeTextEmbedding()
    embedder = FastEmbedEmbedder("some/plain-model", text_embedding=backend)

    embedder.embed_documents(["alt text"])

    assert backend.seen == ["alt text"]


def test_build_index_writes_vectors_and_bm25_tokens(tmp_path: Path) -> None:
    lancedb = pytest.importorskip("lancedb")

    chunks = [
        _chunk("1.1.1#normative#0", "Alt text is required."),
        _chunk("1.1.1#intent#0", "Images need a text alternative."),
        _chunk("1.1.1#examples#0", 'Use alt="" for decorative images.'),
    ]
    chunks_path = tmp_path / "chunks.jsonl"
    chunks_path.write_text(
        "".join(chunk.model_dump_json() + "\n" for chunk in chunks),
        encoding="utf-8",
    )
    embedder = FakeEmbedder()
    index_dir = tmp_path / "index" / "lancedb"

    stats = build_index(
        chunks_path=chunks_path,
        index_dir=index_dir,
        embedder=embedder,
        batch_size=2,
    )

    assert stats["chunks"] == 3
    assert stats["vector_dim"] == embedder.dimension
    assert stats["table_rows"] == 3
    assert embedder.batches == [
        ["Alt text is required.", "Images need a text alternative."],
        ['Use alt="" for decorative images.'],
    ]

    table = lancedb.connect(index_dir).open_table("chunks")
    assert table.count_rows() == 3
    stored = {row["chunk_id"] for row in table.to_arrow().to_pylist()}
    assert stored == {chunk.chunk_id for chunk in chunks}

    tokens = json.loads((tmp_path / "index" / "bm25_tokens.json").read_text(encoding="utf-8"))
    assert [entry["chunk_id"] for entry in tokens] == [chunk.chunk_id for chunk in chunks]
    assert tokens[0]["tokens"][:2] == ["alt", "text"]

    meta = json.loads((tmp_path / "index" / "index_meta.json").read_text(encoding="utf-8"))
    assert meta["vector_dim"] == embedder.dimension
    assert meta["embed_model"] == "fake-embedder"


def test_rebuild_overwrites_existing_table(tmp_path: Path) -> None:
    pytest.importorskip("lancedb")

    chunks_path = tmp_path / "chunks.jsonl"
    chunks_path.write_text(
        _chunk("1.1.1#normative#0", "Alt text.").model_dump_json() + "\n",
        encoding="utf-8",
    )
    index_dir = tmp_path / "index" / "lancedb"

    build_index(chunks_path=chunks_path, index_dir=index_dir, embedder=FakeEmbedder())
    stats = build_index(chunks_path=chunks_path, index_dir=index_dir, embedder=FakeEmbedder())

    assert stats["table_rows"] == 1


def test_load_chunks_rejects_empty_file(tmp_path: Path) -> None:
    empty = tmp_path / "chunks.jsonl"
    empty.write_text("\n\n", encoding="utf-8")

    with pytest.raises(ValueError):
        load_chunks(empty)
