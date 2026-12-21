"""LangGraph audit flow: parse -> axe -> retrieve -> explain -> validate."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any, TypedDict

from pydantic import BaseModel

from wcag_assistant.audit.axe import run_axe, sanitize_html
from wcag_assistant.audit.models import AuditReport, AuditViolationResult, AxeViolation
from wcag_assistant.audit.prompts import (
    build_audit_messages,
    build_audit_retry_messages,
    parse_audit_response,
)
from wcag_assistant.config import Settings
from wcag_assistant.generation.citations import build_sources, validate_answer
from wcag_assistant.generation.guard import looks_like_prompt_leak
from wcag_assistant.i18n.detection import detect_language
from wcag_assistant.i18n.strings import generic_error, refusal
from wcag_assistant.observability import log_event
from wcag_assistant.retrieval.pipeline import Retriever
from wcag_assistant.schemas import Chunk, Locale, RetrievedChunk, Source
from wcag_assistant.tracing import NullTracer, Tracer

AxeRunner = Callable[..., Awaitable[list[AxeViolation]]]


class PreparedViolation(BaseModel):
    violation: AxeViolation
    chunks: list[RetrievedChunk]
    sources: list[Source]


class AuditState(TypedDict, total=False):
    html: str
    language: Locale
    sanitized_html: str
    raw_violations: list[AxeViolation]
    prepared: list[PreparedViolation]
    results: list[AuditViolationResult]
    started: float


def _visible_text(html: str) -> str:
    from bs4 import BeautifulSoup

    try:
        soup = BeautifulSoup(html, "lxml")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return " ".join(soup.get_text(" ").split())[:500]
    except Exception:
        return ""


def _criterion_chunks(retriever: Any, violation: AxeViolation) -> list[Chunk]:
    chunks: list[Chunk] = []
    seen: set[str] = set()

    def add(candidates: list[Chunk]) -> None:
        ordered = sorted(
            candidates,
            key=lambda chunk: (
                0 if chunk.type == "normative" else 1 if chunk.section == "Intent" else 2,
                chunk.chunk_id,
            ),
        )
        for chunk in ordered[:2]:
            if chunk.chunk_id not in seen:
                seen.add(chunk.chunk_id)
                chunks.append(chunk)

    getter = getattr(retriever, "chunks_for_sc", None)
    if callable(getter):
        for sc_id in violation.sc_ids:
            add(list(getter(sc_id)))
            if len(chunks) >= 4:
                break

    if not chunks:
        retrieve = getattr(retriever, "retrieve", None)
        if callable(retrieve):
            query = f"{violation.rule_id} {violation.help} {' '.join(violation.sc_ids)}"
            with suppress(Exception):
                add([item.chunk for item in retrieve(query)][:2])
    return chunks[:4]


def build_audit_graph(
    *,
    retriever: Retriever | Any,
    llm: Any,
    settings: Settings,
    axe_runner: AxeRunner | None = None,
    tracer: Tracer | None = None,
) -> Any:
    """Compile the LangGraph state machine used by ``/api/audit``."""
    from langgraph.graph import END, START, StateGraph

    axe = axe_runner or run_axe
    tracer = tracer or NullTracer()

    async def parse_input(state: AuditState) -> dict[str, Any]:
        with tracer.span("audit_parse_input", input={"length": len(state.get("html", ""))}):
            html = state.get("html", "")
            sanitized = sanitize_html(html)
            text = _visible_text(html)
            language = detect_language(text) if text.strip() else settings.default_locale
            log_event(
                "audit_node",
                node="parse_input",
                language=language.value,
                html_length=len(html),
            )
            return {
                "sanitized_html": sanitized,
                "language": language,
                "started": time.perf_counter(),
            }

    async def run_axe_node(state: AuditState) -> dict[str, Any]:
        with tracer.span("audit_run_axe", input={"chars": len(state["sanitized_html"])}):
            violations = await axe(
                state["sanitized_html"],
                timeout_seconds=settings.audit_timeout_seconds,
                max_violations=settings.audit_max_violations,
            )
            log_event(
                "audit_node",
                node="run_axe",
                violations=len(violations),
                rules=[item.rule_id for item in violations],
            )
            return {"raw_violations": violations}

    async def retrieve_criteria(state: AuditState) -> dict[str, Any]:
        prepared: list[PreparedViolation] = []
        for violation in state.get("raw_violations", []):
            chunks = _criterion_chunks(retriever, violation)
            retrieved = [RetrievedChunk(chunk=chunk) for chunk in chunks]
            prepared.append(
                PreparedViolation(
                    violation=violation,
                    chunks=retrieved,
                    sources=build_sources(retrieved),
                )
            )
        log_event(
            "audit_node",
            node="retrieve_criteria",
            violations=len(prepared),
            with_sources=sum(1 for item in prepared if item.sources),
        )
        return {"prepared": prepared}

    async def explain_and_fix(state: AuditState) -> dict[str, Any]:
        language = state.get("language", settings.default_locale)
        semaphore = asyncio.Semaphore(3)

        async def explain_one(item: PreparedViolation) -> AuditViolationResult:
            violation = item.violation
            base = {
                "rule_id": violation.rule_id,
                "impact": violation.impact,
                "help": violation.help,
                "description": violation.description,
                "sc_ids": violation.sc_ids,
                "nodes": violation.nodes,
            }
            if not item.chunks or not item.sources:
                return AuditViolationResult(**base)

            messages = build_audit_messages(violation, item.chunks, language)
            explanation = ""
            fix = ""
            refused = False
            async with semaphore:
                try:
                    response = await llm.complete(messages)
                    raw_answer = response.text
                    explanation, fix, refused = parse_audit_response(raw_answer, language)
                    validation = validate_answer(f"{explanation}\n{fix}", item.sources)
                    if not refused and (
                        not validation.is_valid or looks_like_prompt_leak(f"{explanation}\n{fix}")
                    ):
                        retry = await llm.complete(build_audit_retry_messages(messages, raw_answer))
                        explanation, fix, refused = parse_audit_response(retry.text, language)
                        validation = validate_answer(f"{explanation}\n{fix}", item.sources)
                except Exception as exc:
                    log_event(
                        "audit_llm_error",
                        rule_id=violation.rule_id,
                        error=type(exc).__name__,
                    )
                    return AuditViolationResult(**base, error=generic_error(language))

            if (
                refused
                or looks_like_prompt_leak(f"{explanation}\n{fix}")
                or not validation.is_valid
            ):
                return AuditViolationResult(
                    **base,
                    explanation=refusal(language),
                    fix="",
                    sources=[],
                    refused=True,
                )

            return AuditViolationResult(
                **base,
                explanation=validate_answer(explanation, item.sources).text,
                fix=validate_answer(fix, item.sources).text,
                sources=item.sources,
            )

        results = list(
            await asyncio.gather(*(explain_one(item) for item in state.get("prepared", [])))
        )
        log_event(
            "audit_node",
            node="explain_and_fix",
            violations=len(results),
            refused=sum(1 for item in results if item.refused),
            errors=sum(1 for item in results if item.error),
        )
        return {"results": results}

    async def validate_citations(state: AuditState) -> dict[str, Any]:
        language = state.get("language", settings.default_locale)
        cleaned: list[AuditViolationResult] = []
        for item in state.get("results", []):
            if item.refused or item.error or not item.sources:
                cleaned.append(item)
                continue
            validation = validate_answer(f"{item.explanation}\n{item.fix}", item.sources)
            if not validation.is_valid or looks_like_prompt_leak(f"{item.explanation}\n{item.fix}"):
                cleaned.append(
                    item.model_copy(
                        update={
                            "explanation": refusal(language),
                            "fix": "",
                            "sources": [],
                            "refused": True,
                        }
                    )
                )
            else:
                cleaned.append(
                    item.model_copy(
                        update={
                            "explanation": validate_answer(item.explanation, item.sources).text,
                            "fix": validate_answer(item.fix, item.sources).text,
                        }
                    )
                )
        log_event("audit_node", node="validate_citations", violations=len(cleaned))
        return {"results": cleaned}

    graph = StateGraph(AuditState)
    graph.add_node("parse_input", parse_input)
    graph.add_node("run_axe", run_axe_node)
    graph.add_node("retrieve_criteria", retrieve_criteria)
    graph.add_node("explain_and_fix", explain_and_fix)
    graph.add_node("validate_citations", validate_citations)
    graph.add_edge(START, "parse_input")
    graph.add_edge("parse_input", "run_axe")
    graph.add_edge("run_axe", "retrieve_criteria")
    graph.add_edge("retrieve_criteria", "explain_and_fix")
    graph.add_edge("explain_and_fix", "validate_citations")
    graph.add_edge("validate_citations", END)
    return graph.compile()


async def run_audit(graph: Any, html: str) -> AuditReport:
    """Invoke the compiled graph and wrap state into the API response."""
    started = time.perf_counter()
    state = await graph.ainvoke({"html": html}, config={"recursion_limit": 20})
    return AuditReport(
        violations=list(state.get("results", [])),
        language=state.get("language", Locale.RU),
        latency_ms=int((time.perf_counter() - started) * 1000),
    )
