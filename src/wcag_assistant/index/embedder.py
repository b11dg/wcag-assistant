"""Embedding backends behind a tiny protocol.

The rest of the code depends only on :class:`Embedder`. That keeps the model
choice, its instruction prefixes and the optional ``fastembed``/``onnxruntime``
import out of call sites, and lets tests use deterministic fakes.

E5-family models were trained with asymmetric instructions: documents are
prefixed with ``"passage: "`` and queries with ``"query: "``. The prefixes are
applied here, once, rather than at every call site.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Embedder(Protocol):
    """Minimal interface required by indexing and retrieval."""

    @property
    def dimension(self) -> int:
        """Size of every returned vector."""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed a batch of documents in input order."""

    def embed_query(self, text: str) -> list[float]:
        """Embed a single search query."""


# Metadata for models that ``fastembed`` does not ship out of the box. The
# default configured model lives here so ``EMBED_MODEL`` can stay a plain name
# in ``.env`` instead of leaking ONNX details into configuration.
_CUSTOM_MODELS: dict[str, dict[str, Any]] = {
    "intfloat/multilingual-e5-small": {
        "hf": "Xenova/multilingual-e5-small",
        "dim": 384,
        "model_file": "onnx/model.onnx",
    },
}

_CUSTOM_MODELS_BY_LOWER = {name.lower(): meta for name, meta in _CUSTOM_MODELS.items()}

_E5_QUERY_PREFIX = "query: "
_E5_PASSAGE_PREFIX = "passage: "


def _instruction_prefixes(model_name: str) -> tuple[str, str]:
    """Return ``(query_prefix, passage_prefix)`` for the model family."""
    if "e5" in model_name.lower():
        return _E5_QUERY_PREFIX, _E5_PASSAGE_PREFIX
    return "", ""


def _ensure_registered(text_embedding: Any, model_name: str) -> None:
    """Register a known custom model if ``fastembed`` lacks it."""
    supported = {entry["model"].lower() for entry in text_embedding.list_supported_models()}
    if model_name.lower() in supported:
        return

    custom = _CUSTOM_MODELS_BY_LOWER.get(model_name.lower())
    if custom is None:
        raise ValueError(
            f"Embedding model {model_name!r} is not supported by fastembed and has no "
            "custom registration; set EMBED_MODEL to a supported multilingual model."
        )

    from fastembed.common.model_description import ModelSource, PoolingType

    text_embedding.add_custom_model(
        model=model_name,
        pooling=PoolingType.MEAN,
        normalization=True,
        sources=ModelSource(hf=custom["hf"]),
        dim=custom["dim"],
        model_file=custom["model_file"],
    )


class FastEmbedEmbedder:
    """``fastembed`` text embeddings with model-specific instruction prefixes."""

    def __init__(
        self,
        model_name: str,
        *,
        cache_dir: str | None = None,
        text_embedding: Any | None = None,
    ) -> None:
        if text_embedding is None:
            from fastembed import TextEmbedding

            _ensure_registered(TextEmbedding, model_name)
            text_embedding = TextEmbedding(model_name=model_name, cache_dir=cache_dir)

        self.model_name = model_name
        self._model = text_embedding
        self._query_prefix, self._passage_prefix = _instruction_prefixes(model_name)

    @property
    def dimension(self) -> int:
        return int(self._model.embedding_size)

    def _embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        return [[float(value) for value in vector] for vector in self._model.embed(list(texts))]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embed([f"{self._passage_prefix}{text}" for text in texts])

    def embed_query(self, text: str) -> list[float]:
        vectors = self._embed([f"{self._query_prefix}{text}"])
        if not vectors:
            raise ValueError("embedding model returned no vector for the query")
        return vectors[0]
