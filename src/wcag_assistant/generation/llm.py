"""Async OpenAI-compatible LLM client.

The SDK is imported lazily so core installs and pure unit tests do not need the
``llm`` extra. Retries cover rate limits, connection failures and 5xx responses;
the disk cache is meant for evals, where free models are rate-limited and
replaying the same prompts should not hit the provider again.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import AsyncIterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_exponential

from wcag_assistant.config import Settings
from wcag_assistant.schemas import Usage


@dataclass(frozen=True)
class LLMResponse:
    text: str
    usage: Usage
    model: str
    cached: bool = False


@dataclass(frozen=True)
class StreamDelta:
    text: str = ""
    usage: Usage | None = None


@runtime_checkable
class ChatModel(Protocol):
    """Interface used by the answer layer; tests inject a stub."""

    async def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse: ...

    def stream(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[StreamDelta]: ...


class DiskCache:
    """Tiny JSON file cache keyed by a hash of the request."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.root / f"{key}.json"

    def get(self, key: str) -> dict[str, Any] | None:
        path = self._path(key)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def set(self, key: str, value: dict[str, Any]) -> None:
        self._path(key).write_text(
            json.dumps(value, ensure_ascii=False),
            encoding="utf-8",
        )


def _is_retryable(exc: BaseException) -> bool:
    try:
        import openai
    except ImportError:  # pragma: no cover - only for core-only installs
        return False

    if isinstance(
        exc,
        (
            openai.RateLimitError,
            openai.APIConnectionError,
            openai.APITimeoutError,
            openai.InternalServerError,
        ),
    ):
        return True
    if isinstance(exc, openai.APIStatusError):
        return exc.status_code >= 500
    return False


def _usage_from(raw: Any) -> Usage:
    if raw is None:
        return Usage()
    return Usage(
        prompt_tokens=int(getattr(raw, "prompt_tokens", 0) or 0),
        completion_tokens=int(getattr(raw, "completion_tokens", 0) or 0),
        total_tokens=int(getattr(raw, "total_tokens", 0) or 0),
    )


class AsyncLLMClient:
    """Chat completions through any OpenAI-compatible endpoint."""

    def __init__(
        self,
        settings: Settings,
        *,
        cache_dir: Path | str | None = None,
        client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._client = client
        self._cache = DiskCache(cache_dir) if cache_dir is not None else None

    @property
    def model(self) -> str:
        return self._settings.llm_model

    def _client_or_raise(self) -> Any:
        if self._client is not None:
            return self._client
        if not self._settings.llm_model:
            raise RuntimeError("LLM_MODEL is not configured")
        api_key = self._settings.llm_api_key.get_secret_value()
        if not api_key:
            raise RuntimeError("LLM_API_KEY is not configured")

        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(
            base_url=self._settings.llm_base_url,
            api_key=api_key,
            timeout=self._settings.llm_timeout_seconds,
        )
        return self._client

    def _parameters(self, temperature: float | None, max_tokens: int | None) -> tuple[float, int]:
        return (
            self._settings.llm_temperature if temperature is None else temperature,
            self._settings.max_output_tokens if max_tokens is None else max_tokens,
        )

    def _cache_key(
        self,
        messages: Sequence[Mapping[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        payload = {
            "model": self._settings.llm_model,
            "messages": list(messages),
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    async def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        temperature, max_tokens = self._parameters(temperature, max_tokens)
        key = self._cache_key(messages, temperature, max_tokens)

        if self._cache is not None:
            cached = self._cache.get(key)
            if cached is not None:
                return LLMResponse(
                    text=str(cached["text"]),
                    usage=Usage.model_validate(cached["usage"]),
                    model=self._settings.llm_model,
                    cached=True,
                )

        client = self._client_or_raise()
        response: Any = None
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception(_is_retryable),
            reraise=True,
        ):
            with attempt:
                response = await client.chat.completions.create(
                    model=self._settings.llm_model,
                    messages=list(messages),
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

        text = response.choices[0].message.content or ""
        usage = _usage_from(getattr(response, "usage", None))
        result = LLMResponse(text=text, usage=usage, model=self._settings.llm_model)

        if self._cache is not None:
            self._cache.set(key, {"text": text, "usage": usage.model_dump()})
        return result

    async def stream(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[StreamDelta]:
        temperature, max_tokens = self._parameters(temperature, max_tokens)
        client = self._client_or_raise()

        stream: Any = None
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception(_is_retryable),
            reraise=True,
        ):
            with attempt:
                stream = await client.chat.completions.create(
                    model=self._settings.llm_model,
                    messages=list(messages),
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                    stream_options={"include_usage": True},
                )

        usage: Usage | None = None
        async for chunk in stream:
            raw_usage = getattr(chunk, "usage", None)
            if raw_usage is not None:
                usage = _usage_from(raw_usage)

            choices = getattr(chunk, "choices", None) or []
            if not choices:
                continue
            delta = getattr(choices[0], "delta", None)
            text = getattr(delta, "content", None) or ""
            if text:
                yield StreamDelta(text=text)

        if usage is not None:
            yield StreamDelta(usage=usage)
