"""Integration test for the LanceDB vector store."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from wcag_assistant.index.build import build_index
from wcag_assistant.retrieval.vector import LanceVectorStore
from wcag_assistant.schemas import Chunk

_VECTORS = {
    "A": [1.0, 0.0, 0.0],
    "B": [0.0, 1.0, 0.0],
    "C": [0.0, 0.0, 1.0],
}


class OneHotEmbedder:
    dimension = 3
    model_name = "one-hot"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [_VECTORS[text] for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return _VECTORS[text]


def _chunk(index: int, text: str) -> Chunk:
    return Chunk(
        chunk_id=f"1.1.1#section{index}#0",
        parent_id="1.1.1",
        sc_id="1.1.1",
        sc_title="Non-text Content",
        level="A",
        principle="Perceivable",
        guideline="Text Alternatives",
        section=f"Section {index}",
        type="understanding",
        url_tr="https://www.w3.org/TR/WCAG22/#non-text-content",
        url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html",
        text=text,
    )


def test_searches_and_loads_metadata(tmp_path: Path) -> None:
    pytest.importorskip("lancedb")

    chunks = [_chunk(index, text) for index, text in enumerate("ABC")]
    chunks_path = tmp_path / "chunks.jsonl"
    chunks_path.write_text(
        "".join(chunk.model_dump_json() + "\n" for chunk in chunks),
        encoding="utf-8",
    )
    build_index(
        chunks_path=chunks_path,
        index_dir=tmp_path / "index" / "lancedb",
        embedder=OneHotEmbedder(),
    )

    store = LanceVectorStore(
        tmp_path / "index" / "lancedb",
        embedder=OneHotEmbedder(),
    )

    hits = store.search("B", k=2)

    assert hits[0].chunk.text == "B"
    assert hits[0].score == pytest.approx(1.0)
    assert len(store.all_chunks()) == 3
    assert set(store.get_chunks(["1.1.1#section0#0"])) == {"1.1.1#section0#0"}
    assert store.search("  ", k=2) == []


def test_missing_index_is_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        LanceVectorStore(tmp_path / "missing", embedder=OneHotEmbedder())
