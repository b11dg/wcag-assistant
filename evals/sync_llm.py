"""Synchronous LLM helper for retrieval-config E (query rewrite).

The production pipeline is async, but evals are a batch process and the
rewriter is a plain callable. Keeping this adapter in ``evals`` avoids mixing a
sync client into the async answer path.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from wcag_assistant.config import Settings
from wcag_assistant.generation.llm import DiskCache

REWRITE_PROMPT = (
    "Rewrite the developer's web-accessibility question as a short English search "
    "query. Keep WCAG success-criterion numbers and technical tokens such as "
    "aria-live or role=dialog. Return only the query."
)


class SyncQueryRewriter:
    def __init__(
        self,
        settings: Settings,
        *,
        cache_dir: Path | str | None = None,
        client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._cache = DiskCache(cache_dir) if cache_dir is not None else None
        self._client = client

    def _key(self, question: str) -> str:
        payload = f"{self._settings.llm_model}\0{REWRITE_PROMPT}\0{question}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _client_or_raise(self) -> Any:
        if self._client is not None:
            return self._client
        if not self._settings.llm_model:
            raise RuntimeError("LLM_MODEL is not configured")
        if not self._settings.llm_api_key.get_secret_value():
            raise RuntimeError("LLM_API_KEY is not configured for query rewrite")

        from openai import OpenAI

        self._client = OpenAI(
            base_url=self._settings.llm_base_url,
            api_key=self._settings.llm_api_key.get_secret_value(),
            timeout=self._settings.llm_timeout_seconds,
        )
        return self._client

    def __call__(self, question: str) -> str:
        key = self._key(question)
        if self._cache is not None:
            cached = self._cache.get(key)
            if cached is not None:
                return str(cached["query"])

        client = self._client_or_raise()
        response = client.chat.completions.create(
            model=self._settings.llm_model,
            messages=[
                {"role": "system", "content": REWRITE_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0.0,
            max_tokens=60,
        )
        query = (response.choices[0].message.content or "").strip() or question

        if self._cache is not None:
            self._cache.set(key, {"query": query})
        return query
