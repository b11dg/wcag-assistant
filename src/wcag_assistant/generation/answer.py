"""Answer generation: guard, retrieve, ground, validate citations, stream.

The answer layer is intentionally synchronous around the retrieval step and
async around the LLM. In streaming mode tokens are emitted as they arrive; the
final event is authoritative because a citation failure can replace the
streamed text with a retry or a localized refusal.
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from contextlib import suppress

from wcag_assistant.config import Settings
from wcag_assistant.generation.citations import build_sources, validate_answer
from wcag_assistant.generation.guard import (
    QuestionRejected,
    looks_like_injection,
    looks_like_prompt_leak,
    sanitize_question,
)
from wcag_assistant.generation.llm import ChatModel
from wcag_assistant.generation.prompts import (
    ANSWER_PROMPT_VERSION,
    build_citation_retry_messages,
    build_messages,
    select_context,
)
from wcag_assistant.i18n.detection import detect_language
from wcag_assistant.i18n.strings import (
    api_message,
    empty_question,
    generic_error,
    question_too_long,
    refusal,
)
from wcag_assistant.observability import log_event, log_suspicious_question
from wcag_assistant.retrieval.pipeline import RetrievalConfig, Retriever
from wcag_assistant.schemas import (
    ChatEvent,
    ErrorEvent,
    FinalEvent,
    Locale,
    RetrievalEvent,
    RetrievedChunk,
    Source,
    TokenEvent,
    Usage,
)
from wcag_assistant.tracing import NullTracer, Tracer


def _latency_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def _top_score(results: list[RetrievedChunk]) -> float:
    top = results[0]
    return top.rerank_score if top.rerank_score is not None else top.fused_score


def _usage_or(usage: Usage | None, fallback: Usage | None) -> Usage | None:
    if usage is not None and usage.total_tokens > 0:
        return usage
    return fallback


async def stream_answer(
    question: str,
    *,
    retriever: Retriever,
    llm: ChatModel,
    settings: Settings,
    retrieval_config: RetrievalConfig | None = None,
    stream: bool = True,
    tracer: Tracer | None = None,
) -> AsyncIterator[ChatEvent]:
    """Yield retrieval, token/final events for one question."""
    tracer = tracer or NullTracer()
    started = time.perf_counter()
    language = detect_language(question) if question.strip() else settings.default_locale

    try:
        cleaned = sanitize_question(question, max_chars=settings.max_question_chars)
    except QuestionRejected as exc:
        message = (
            empty_question(language)
            if exc.code == "empty_question"
            else question_too_long(language)
        )
        yield FinalEvent(
            text=message,
            refused=True,
            language=language,
            latency_ms=_latency_ms(started),
        )
        return

    language = detect_language(cleaned)
    if looks_like_injection(cleaned):
        log_suspicious_question(cleaned, language.value)

    if not settings.llm_model or not settings.llm_api_key.get_secret_value():
        yield ErrorEvent(
            code="llm_not_configured",
            message=api_message("llm_not_configured", language),
        )
        return

    try:
        retrieved = retriever.retrieve(cleaned, retrieval_config)
    except Exception as exc:
        log_event("retrieval_error", error=type(exc).__name__)
        yield ErrorEvent(code="retrieval_error", message=generic_error(language))
        return

    if not retrieved or _top_score(retrieved) < settings.refuse_below_score:
        yield FinalEvent(
            text=refusal(language),
            refused=True,
            language=language,
            latency_ms=_latency_ms(started),
        )
        return

    selection = select_context(retrieved, settings.max_context_tokens)
    sources = build_sources(selection.chunks)
    messages = build_messages(cleaned, selection.chunks)

    yield RetrievalEvent(sources=sources)

    with tracer.span(
        "generate",
        input={"question_length": len(cleaned), "sources": len(sources)},
        generation=True,
    ) as span:
        async for event in _generate_events(
            messages=messages,
            sources=sources,
            llm=llm,
            settings=settings,
            language=language,
            started=started,
            stream=stream,
        ):
            if isinstance(event, FinalEvent):
                if span is not None:
                    usage_details = None
                    if event.usage is not None:
                        usage_details = {
                            "input": event.usage.prompt_tokens,
                            "output": event.usage.completion_tokens,
                            "total": event.usage.total_tokens,
                        }
                    with suppress(Exception):
                        span.update(
                            output={"text": event.text, "refused": event.refused},
                            usage_details=usage_details,
                            metadata={
                                "language": event.language.value,
                                "prompt_version": ANSWER_PROMPT_VERSION,
                                "latency_ms": event.latency_ms,
                            },
                            model=settings.llm_model,
                        )
            elif isinstance(event, ErrorEvent) and span is not None:
                with suppress(Exception):
                    span.update(level="ERROR", status_message=event.code)
            yield event


async def _generate_events(
    *,
    messages: list[dict[str, str]],
    sources: list[Source],
    llm: ChatModel,
    settings: Settings,
    language: Locale,
    started: float,
    stream: bool,
) -> AsyncIterator[ChatEvent]:
    usage: Usage | None = None
    if stream:
        parts: list[str] = []
        try:
            async for delta in llm.stream(messages):
                if delta.text:
                    parts.append(delta.text)
                    yield TokenEvent(text=delta.text)
                if delta.usage is not None:
                    usage = delta.usage
        except Exception as exc:
            log_event("llm_stream_error", error=type(exc).__name__)
            yield ErrorEvent(code="llm_error", message=generic_error(language))
            return
        text = "".join(parts)
    else:
        try:
            response = await llm.complete(messages)
        except Exception as exc:
            log_event("llm_error", error=type(exc).__name__)
            yield ErrorEvent(code="llm_error", message=generic_error(language))
            return
        text = response.text
        usage = response.usage

    validation = validate_answer(text, sources)
    if looks_like_prompt_leak(validation.text):
        log_event("prompt_leak_blocked")
        yield FinalEvent(
            text=refusal(language),
            sources=[],
            refused=True,
            language=language,
            usage=usage,
            latency_ms=_latency_ms(started),
        )
        return

    if not validation.is_valid:
        try:
            retry = await llm.complete(build_citation_retry_messages(messages, text))
        except Exception as exc:
            log_event("llm_retry_error", error=type(exc).__name__)
            yield ErrorEvent(code="llm_error", message=generic_error(language))
            return

        usage = _usage_or(retry.usage, usage)
        validation = validate_answer(retry.text, sources)
        if not validation.is_valid or looks_like_prompt_leak(validation.text):
            yield FinalEvent(
                text=refusal(language),
                sources=[],
                refused=True,
                language=language,
                usage=usage,
                latency_ms=_latency_ms(started),
            )
            return

    refused = validation.is_refusal
    yield FinalEvent(
        text=validation.text,
        sources=[] if refused else sources,
        refused=refused,
        language=language,
        usage=usage,
        latency_ms=_latency_ms(started),
    )


async def answer_question(
    question: str,
    *,
    retriever: Retriever,
    llm: ChatModel,
    settings: Settings,
    retrieval_config: RetrievalConfig | None = None,
    tracer: Tracer | None = None,
) -> FinalEvent | ErrorEvent:
    """Non-streaming wrapper for evals: consume the stream and return the end."""
    result: FinalEvent | ErrorEvent | None = None
    async for event in stream_answer(
        question,
        retriever=retriever,
        llm=llm,
        settings=settings,
        retrieval_config=retrieval_config,
        stream=False,
        tracer=tracer,
    ):
        if isinstance(event, (FinalEvent, ErrorEvent)):
            result = event
    if result is None:
        raise RuntimeError("answer stream produced no final event")
    return result


def localized_refusal(language: Locale) -> str:
    """Convenience for callers that only need the refusal sentence."""
    return refusal(language)
