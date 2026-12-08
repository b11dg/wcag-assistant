"""Cross-encoder reranking with Flashrank.

Flashrank runs an ONNX cross-encoder on CPU. The model is English, so the
pipeline reranks with the translated/normalized query for RU/UA questions. The
wrapper keeps ``flashrank``/``onnxruntime`` imports out of module import time,
which keeps unit tests and core-only installs light.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Reranker(Protocol):
    """Scores documents against a query; higher is better."""

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        """Return one score per document, in input order."""


class FlashrankReranker:
    """Thin adapter around ``flashrank.Ranker``."""

    def __init__(
        self,
        model_name: str,
        *,
        cache_dir: str | None = None,
        ranker: Any | None = None,
    ) -> None:
        if ranker is None:
            from flashrank import Ranker

            ranker = Ranker(model_name=model_name, cache_dir=cache_dir or "/tmp")

        self.model_name = model_name
        self._ranker = ranker

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        if not documents:
            return []

        from flashrank import RerankRequest

        passages: list[dict[str, Any]] = [
            {"id": str(index), "text": document} for index, document in enumerate(documents)
        ]
        results = self._ranker.rerank(RerankRequest(query=query, passages=passages))
        scores = {int(result["id"]): float(result["score"]) for result in results}
        return [scores.get(index, 0.0) for index in range(len(documents))]
