"""Tests for the LLM client adapter and its disk cache."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from wcag_assistant.config import Settings
from wcag_assistant.generation.llm import AsyncLLMClient, DiskCache


class FakeCompletions:
    def __init__(self) -> None:
        self.calls = 0
        self.last_kwargs: dict | None = None
        self.stream_chunks: list[tuple[str, object | None]] = []

    async def create(self, **kwargs):
        self.calls += 1
        self.last_kwargs = kwargs
        if kwargs.get("stream"):
            chunks = list(self.stream_chunks)

            async def iterator():
                for text, usage in chunks:
                    choices = [SimpleNamespace(delta=SimpleNamespace(content=text))] if text else []
                    yield SimpleNamespace(choices=choices, usage=usage)

            return iterator()

        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Answer [1]."))],
            usage=SimpleNamespace(prompt_tokens=3, completion_tokens=4, total_tokens=7),
        )


class FakeClient:
    def __init__(self) -> None:
        self.chat = SimpleNamespace(completions=FakeCompletions())


def _settings(**overrides) -> Settings:
    values = {
        "llm_model": "test-model",
        "llm_api_key": "secret",
        "llm_temperature": 0.1,
        "max_output_tokens": 100,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


async def test_complete_maps_text_and_usage(tmp_path: Path) -> None:
    backend = FakeClient()
    client = AsyncLLMClient(_settings(), cache_dir=tmp_path, client=backend)

    response = await client.complete([{"role": "user", "content": "hi"}])

    assert response.text == "Answer [1]."
    assert response.usage.total_tokens == 7
    assert response.cached is False
    assert backend.chat.completions.last_kwargs["temperature"] == 0.1
    assert backend.chat.completions.last_kwargs["max_tokens"] == 100


async def test_repeated_completion_uses_disk_cache(tmp_path: Path) -> None:
    backend = FakeClient()
    client = AsyncLLMClient(_settings(), cache_dir=tmp_path, client=backend)
    messages = [{"role": "user", "content": "hi"}]

    first = await client.complete(messages)
    second = await client.complete(messages)

    assert first.cached is False
    assert second.cached is True
    assert backend.chat.completions.calls == 1


async def test_stream_emits_text_and_usage() -> None:
    backend = FakeClient()
    usage = SimpleNamespace(prompt_tokens=1, completion_tokens=2, total_tokens=3)
    backend.chat.completions.stream_chunks = [("Hi ", None), ("there", None), ("", usage)]
    client = AsyncLLMClient(_settings(), client=backend)

    deltas = [delta async for delta in client.stream([{"role": "user", "content": "hi"}])]

    assert "".join(delta.text for delta in deltas) == "Hi there"
    assert deltas[-1].usage is not None
    assert deltas[-1].usage.total_tokens == 3


async def test_missing_credentials_are_reported() -> None:
    client = AsyncLLMClient(Settings(_env_file=None))

    with pytest.raises(RuntimeError, match="LLM_MODEL"):
        await client.complete([{"role": "user", "content": "hi"}])


def test_disk_cache_roundtrip(tmp_path: Path) -> None:
    cache = DiskCache(tmp_path)

    assert cache.get("missing") is None
    cache.set("key", {"text": "value"})
    assert cache.get("key") == {"text": "value"}
