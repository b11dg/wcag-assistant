"""Optional Langfuse tracing.

Tracing is a no-op unless both Langfuse keys are configured. Instrumentation
uses a tiny protocol so tests and core installs never import the SDK.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from typing import Any, Protocol, runtime_checkable

from wcag_assistant.config import Settings
from wcag_assistant.observability import log_event


@runtime_checkable
class Span(Protocol):
    def update(self, **kwargs: Any) -> Any: ...


@runtime_checkable
class Tracer(Protocol):
    def span(
        self,
        name: str,
        *,
        input: Any = None,
        metadata: Mapping[str, Any] | None = None,
        generation: bool = False,
    ) -> Any: ...

    def flush(self) -> None: ...

    def shutdown(self) -> None: ...


class NullTracer:
    """No-op tracer used when Langfuse keys are absent."""

    @contextmanager
    def span(
        self,
        name: str,
        *,
        input: Any = None,
        metadata: Mapping[str, Any] | None = None,
        generation: bool = False,
    ) -> Iterator[None]:
        yield None

    def flush(self) -> None:
        return None

    def shutdown(self) -> None:
        return None


class LangfuseTracer:
    def __init__(self, public_key: str, secret_key: str, host: str) -> None:
        from langfuse import Langfuse

        self._client = Langfuse(public_key=public_key, secret_key=secret_key, host=host)

    @contextmanager
    def span(
        self,
        name: str,
        *,
        input: Any = None,
        metadata: Mapping[str, Any] | None = None,
        generation: bool = False,
    ) -> Iterator[Any]:
        try:
            observation = self._client.start_as_current_observation(
                name=name,
                as_type="generation" if generation else "span",
                input=input,
                metadata=dict(metadata or {}),
            )
        except Exception as exc:
            log_event("langfuse_span_error", error=type(exc).__name__)
            yield None
            return

        with observation as span:
            try:
                yield span
            except Exception as exc:
                with suppress(Exception):
                    span.update(level="ERROR", status_message=type(exc).__name__)
                raise

    def flush(self) -> None:
        try:
            self._client.flush()
        except Exception as exc:
            log_event("langfuse_flush_error", error=type(exc).__name__)

    def shutdown(self) -> None:
        try:
            self._client.shutdown()
        except Exception as exc:
            log_event("langfuse_shutdown_error", error=type(exc).__name__)


def build_tracer(settings: Settings) -> Tracer:
    public_key = settings.langfuse_public_key
    secret_key = settings.langfuse_secret_key.get_secret_value()
    if not public_key or not secret_key:
        return NullTracer()
    try:
        return LangfuseTracer(public_key, secret_key, settings.langfuse_host)
    except Exception as exc:
        log_event("langfuse_init_error", error=type(exc).__name__)
        return NullTracer()
