"""FastAPI application: SSE chat, health, SC deeplinks and request guards."""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from wcag_assistant.api.limits import InMemoryRateLimiter
from wcag_assistant.api.models import (
    AuditRequest,
    ChatRequest,
    ErrorBody,
    HealthResponse,
    SuccessCriterionResponse,
)
from wcag_assistant.audit.graph import build_audit_graph, run_audit
from wcag_assistant.audit.models import AuditReport
from wcag_assistant.config import Settings, get_settings
from wcag_assistant.generation.answer import stream_answer
from wcag_assistant.generation.llm import AsyncLLMClient
from wcag_assistant.generation.prompts import ANSWER_PROMPT_VERSION
from wcag_assistant.i18n.strings import api_message
from wcag_assistant.observability import log_event
from wcag_assistant.retrieval.pipeline import RetrievalConfig, build_default_pipeline
from wcag_assistant.schemas import ErrorEvent, FinalEvent
from wcag_assistant.tracing import NullTracer, Tracer, build_tracer

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


@dataclass
class ChatState:
    settings: Settings
    limiter: InMemoryRateLimiter
    pipeline: Any | None = None
    llm: Any | None = None
    tracer: Tracer = field(default_factory=NullTracer)
    startup_error: str | None = None
    audit_graph: Any | None = None
    axe_runner: Any | None = None


def corpus_snapshot() -> str:
    snapshots = sorted(Path("data/raw").glob("wcag22-*.json"))
    return snapshots[-1].stem if snapshots else "unknown"


def _error(
    status: int,
    code: str,
    message: str,
    *,
    request_id: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorBody(code=code, message=message)
    response = JSONResponse(body.model_dump(), status_code=status, headers=headers)
    if request_id is not None:
        response.headers["X-Request-ID"] = request_id
    return response


def _sse(event: Any) -> str:
    return f"event: {event.type}\ndata: {event.model_dump_json()}\n\n"


def create_app(
    *,
    settings: Settings | None = None,
    pipeline: Any | None = None,
    llm: Any | None = None,
    limiter: InMemoryRateLimiter | None = None,
    tracer: Tracer | None = None,
    axe_runner: Any | None = None,
) -> FastAPI:
    """Build the API; tests inject a stub retriever and LLM."""
    settings = settings or get_settings()
    state = ChatState(
        settings=settings,
        limiter=limiter or InMemoryRateLimiter(settings.rate_limit_per_minute),
        pipeline=pipeline,
        llm=llm,
        tracer=tracer or build_tracer(settings),
        axe_runner=axe_runner,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if state.pipeline is None:
            try:
                state.pipeline = await asyncio.to_thread(
                    build_default_pipeline,
                    settings,
                    tracer=state.tracer,
                )
            except Exception as exc:
                state.startup_error = type(exc).__name__
        if state.llm is None:
            state.llm = AsyncLLMClient(settings)
        yield
        state.tracer.shutdown()

    app = FastAPI(
        title="WCAG Assistant",
        version="0.1.0",
        debug=False,
        lifespan=lifespan,
    )
    app.state.chat = state

    @app.middleware("http")
    async def request_guard(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()

        if request.method == "POST" and request.url.path in {"/api/chat", "/api/audit"}:
            content_length = request.headers.get("content-length")
            if content_length is not None:
                try:
                    too_large = int(content_length) > settings.max_body_bytes
                except ValueError:
                    too_large = True
                if too_large:
                    return _error(
                        413,
                        "body_too_large",
                        api_message("body_too_large", settings.default_locale),
                        request_id=request_id,
                    )

            client = request.client.host if request.client else "unknown"
            if not await state.limiter.allow(client):
                retry_after = await state.limiter.retry_after(client)
                return _error(
                    429,
                    "rate_limited",
                    api_message("rate_limited", settings.default_locale),
                    request_id=request_id,
                    headers={"Retry-After": str(retry_after)},
                )

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        log_event(
            "http_request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origin_list),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.post("/api/chat")
    async def chat(request: Request, payload: ChatRequest):
        pipeline = state.pipeline
        llm = state.llm
        if pipeline is None or llm is None:
            return _error(
                503,
                "index_unavailable",
                api_message("index_unavailable", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )

        request_id = getattr(request.state, "request_id", None)
        retrieval_config = RetrievalConfig.from_settings(settings)

        async def event_stream() -> AsyncIterator[str]:
            if settings.log_question_text:
                log_event("chat_question", request_id=request_id, question=payload.question)

            try:
                async for event in stream_answer(
                    payload.question,
                    retriever=pipeline,
                    llm=llm,
                    settings=settings,
                    retrieval_config=retrieval_config,
                    tracer=state.tracer,
                ):
                    if await request.is_disconnected():
                        log_event("chat_disconnected", request_id=request_id)
                        return

                    if isinstance(event, FinalEvent):
                        log_event(
                            "chat_final",
                            request_id=request_id,
                            refused=event.refused,
                            language=event.language.value,
                            prompt_version=ANSWER_PROMPT_VERSION,
                            prompt_tokens=event.usage.prompt_tokens if event.usage else 0,
                            completion_tokens=event.usage.completion_tokens if event.usage else 0,
                            latency_ms=event.latency_ms,
                        )
                    elif isinstance(event, ErrorEvent):
                        log_event(
                            "chat_error",
                            request_id=request_id,
                            code=event.code,
                        )
                    yield _sse(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log_event("chat_stream_error", request_id=request_id, error=type(exc).__name__)
                yield _sse(
                    ErrorEvent(
                        code="internal_error",
                        message=api_message("internal_error", settings.default_locale),
                    )
                )

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers=SSE_HEADERS,
        )

    @app.post("/api/audit", response_model=AuditReport)
    async def audit(request: Request, payload: AuditRequest):
        pipeline = state.pipeline
        llm = state.llm
        if pipeline is None or llm is None:
            return _error(
                503,
                "index_unavailable",
                api_message("index_unavailable", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )
        if not settings.llm_model or not settings.llm_api_key.get_secret_value():
            return _error(
                503,
                "llm_not_configured",
                api_message("llm_not_configured", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )

        html = payload.html
        if not html.strip():
            return _error(
                422,
                "invalid_html",
                api_message("invalid_html", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )
        if len(html) > settings.audit_max_html_chars:
            return _error(
                413,
                "html_too_large",
                api_message("html_too_large", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )

        if state.audit_graph is None:
            state.audit_graph = build_audit_graph(
                retriever=pipeline,
                llm=llm,
                settings=settings,
                axe_runner=state.axe_runner,
                tracer=state.tracer,
            )

        request_id = getattr(request.state, "request_id", None)
        try:
            report = await run_audit(state.audit_graph, html)
        except TimeoutError:
            log_event("audit_timeout", request_id=request_id)
            return _error(
                504,
                "audit_timeout",
                api_message("audit_timeout", settings.default_locale),
                request_id=request_id,
            )
        except Exception as exc:
            log_event("audit_error", request_id=request_id, error=type(exc).__name__)
            return _error(
                500,
                "audit_failed",
                api_message("audit_failed", settings.default_locale),
                request_id=request_id,
            )
        log_event(
            "audit_complete",
            request_id=request_id,
            violations=len(report.violations),
            latency_ms=report.latency_ms,
        )
        return report

    @app.get("/api/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        index_loaded = state.pipeline is not None
        return HealthResponse(
            status="ok" if index_loaded else "degraded",
            index_loaded=index_loaded,
            corpus_snapshot=corpus_snapshot(),
            embed_model=settings.embed_model,
            rerank_model=settings.rerank_model,
            llm_model=settings.llm_model,
            llm_configured=bool(settings.llm_model and settings.llm_api_key.get_secret_value()),
        )

    @app.get("/api/sc/{sc_id}", response_model=SuccessCriterionResponse)
    async def success_criterion(sc_id: str, request: Request):
        if state.pipeline is None:
            return _error(
                503,
                "index_unavailable",
                api_message("index_unavailable", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )
        chunks = state.pipeline.chunks_for_sc(sc_id)
        if not chunks:
            return _error(
                404,
                "criterion_not_found",
                api_message("criterion_not_found", settings.default_locale),
                request_id=getattr(request.state, "request_id", None),
            )
        chunk = next((item for item in chunks if item.type == "normative"), chunks[0])
        return SuccessCriterionResponse(
            sc_id=chunk.sc_id,
            title=chunk.sc_title,
            level=chunk.level,
            principle=chunk.principle,
            guideline=chunk.guideline,
            url_tr=chunk.url_tr,
            url_understanding=chunk.url_understanding,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _: RequestValidationError):
        return _error(
            422,
            "validation_error",
            api_message("validation_error", settings.default_locale),
            request_id=getattr(request.state, "request_id", None),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        is_sc_route = exc.status_code == 404 and request.url.path.startswith("/api/sc/")
        if is_sc_route:
            code, message = (
                "criterion_not_found",
                api_message("criterion_not_found", settings.default_locale),
            )
        elif exc.status_code == 404:
            code, message = "not_found", api_message("not_found", settings.default_locale)
        else:
            code, message = "http_error", api_message("validation_error", settings.default_locale)
        return _error(
            exc.status_code,
            code,
            message,
            request_id=getattr(request.state, "request_id", None),
        )

    @app.exception_handler(Exception)
    async def unhandled_error(request: Request, exc: Exception):
        log_event(
            "unhandled_error",
            request_id=getattr(request.state, "request_id", None),
            error=type(exc).__name__,
        )
        return _error(
            500,
            "internal_error",
            api_message("internal_error", settings.default_locale),
            request_id=getattr(request.state, "request_id", None),
        )

    _mount_frontend(app, settings.frontend_dir)

    return app


def _mount_frontend(app: FastAPI, directory: str) -> None:
    """Serve the built SPA when present, keeping API routes and JSON 404s intact.

    The mount is registered after every API route, so ``/api/*`` and the docs
    still win. ``StaticFiles`` raises a 404 that the registered handler converts
    to the structured ``not_found`` body, which keeps unknown routes consistent.
    """
    dist = Path(directory)
    index = dist / "index.html"
    if not index.is_file():
        return

    def spa_page() -> FileResponse:
        return FileResponse(index)

    for route in ("/chat", "/audit"):
        app.add_api_route(route, spa_page, methods=["GET"], include_in_schema=False)

    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")


app = create_app()
