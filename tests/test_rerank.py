"""Tests for the Flashrank adapter (no model download)."""

from __future__ import annotations

from typing import Any

from wcag_assistant.retrieval.rerank import FlashrankReranker


class FakeRanker:
    """Returns descending scores and shuffles the passages."""

    def __init__(self) -> None:
        self.requests: list[Any] = []

    def rerank(self, request: Any) -> list[dict[str, Any]]:
        self.requests.append(request)
        scored = [
            {**passage, "score": 1.0 / (index + 1)}
            for index, passage in enumerate(request.passages)
        ]
        return list(reversed(scored))


def test_scores_are_returned_in_input_order() -> None:
    backend = FakeRanker()
    reranker = FlashrankReranker("unused", ranker=backend)

    scores = reranker.rerank("target size", ["first", "second", "third"])

    assert scores == [1.0, 0.5, 1.0 / 3]
    assert backend.requests[0].query == "target size"
    assert [passage["text"] for passage in backend.requests[0].passages] == [
        "first",
        "second",
        "third",
    ]


def test_empty_documents_skip_the_model() -> None:
    backend = FakeRanker()
    reranker = FlashrankReranker("unused", ranker=backend)

    assert reranker.rerank("query", []) == []
    assert backend.requests == []
