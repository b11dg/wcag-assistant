"""Structured JSON logging.

Observability stays deliberately small in v1: one JSON object per line through
the standard library. Langfuse tracing can be layered on later without changing
call sites.
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

_LOGGER = logging.getLogger("wcag_assistant")


def log_event(event: str, **fields: Any) -> None:
    """Log one structured event."""
    _LOGGER.info(json.dumps({"event": event, **fields}, ensure_ascii=False, default=str))


def log_suspicious_question(question: str, language: str) -> None:
    """Log an injection-looking question without storing its text."""
    _LOGGER.warning(
        json.dumps(
            {
                "event": "suspicious_question",
                "language": language,
                "length": len(question),
                "sha256": hashlib.sha256(question.encode("utf-8")).hexdigest()[:16],
            },
            ensure_ascii=False,
        )
    )
