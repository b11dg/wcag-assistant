"""Tests for the optional tracing adapter."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import contextmanager

from wcag_assistant.config import Settings
from wcag_assistant.generation.answer import stream_answer
from wcag_assistant.generation.llm import LLMResponse, StreamDelta
from wcag_assistant.schemas import Chunk, FinalEvent, RetrievedChunk, Usage
from wcag_assistant.tracing import NullTracer, build_tracer


class RecordingSpan:
    def __init__(self) -> None:
        self.updates: list[dict] = []

    def update(self, **kwargs) -> None:
        self.updates.append(kwargs)


class RecordingTracer:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict, RecordingSpan]] = []

    @contextmanager
    def span(self, name: str, **kwargs):
        span = RecordingSpan()
        self.calls.append((name, kwargs, span))
        yield span

    def flush(self) -> None:
        return None

    def shutdown(self) -> None:
        return None


class Retriever:
    def __init__(self) -> None:
        self.chunk = Chunk(
            chunk_id="1.4.3#normative#0",
            parent_id="1.4.3",
            sc_id="1.4.3",
            sc_title="Contrast (Minimum)",
            level="AA",
            principle="Perceivable",
            guideline="Distinguishable",
            section="Normative",
            type="normative",
            url_tr="https://www.w3.org/TR/WCAG22/#contrast-minimum",
            url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html",
            text="Normal text needs a 4.5:1 contrast ratio.",
        )

    def retrieve(self, question: str, config=None) -> list[RetrievedChunk]:
        return [RetrievedChunk(chunk=self.chunk, fused_score=0.9, rerank_score=0.9)]


class LLM:
    async def complete(self, messages, *, temperature=None, max_tokens=None) -> LLMResponse:
        return LLMResponse(text="Normal text needs 4.5:1 [1].", usage=Usage(), model="fake")

    async def stream(
        self, messages, *, temperature=None, max_tokens=None
    ) -> AsyncIterator[StreamDelta]:
        yield StreamDelta(text="Normal text needs 4.5:1 [1].")
        yield StreamDelta(usage=Usage(prompt_tokens=3, completion_tokens=4, total_tokens=7))


def test_null_tracer_is_used_without_keys() -> None:
    tracer = build_tracer(Settings(_env_file=None))

    assert isinstance(tracer, NullTracer)
    with tracer.span("test") as span:
        assert span is None


async def test_generate_span_receives_usage_and_refusal() -> None:
    tracer = RecordingTracer()
    settings = Settings(_env_file=None, llm_model="fake", llm_api_key="secret")
    events = [
        event
        async for event in stream_answer(
            "What contrast is required?",
            retriever=Retriever(),
            llm=LLM(),
            settings=settings,
            tracer=tracer,
        )
    ]

    final = next(event for event in events if isinstance(event, FinalEvent))
    assert final.refused is False
    assert len(tracer.calls) == 1
    name, kwargs, span = tracer.calls[0]
    assert name == "generate"
    assert kwargs["generation"] is True
    update = span.updates[0]
    assert update["output"]["refused"] is False
    assert update["usage_details"]["total"] == 7
    assert update["metadata"]["prompt_version"] == "v1"
