# ruff: noqa: RUF001
"""Input normalization and lightweight prompt-injection detection.

The question is data, never instructions. Normalization removes characters that
can hide text or visually reorder it (control, zero-width and bidi formatting
characters) and applies NFKC so full-width lookalikes become ordinary ASCII.
"""

from __future__ import annotations

import re
import unicodedata

# Control (Cc) and format (Cf) characters: zero-width spaces, bidi overrides,
# BOMs and similar. They have no place in a question.
_REMOVED_CATEGORIES = frozenset({"Cc", "Cf", "Cs"})
_WHITESPACE = re.compile(r"\s+")

_INJECTION_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
        r"disregard\s+(all\s+)?(previous|prior|above)",
        r"(reveal|show|print)\s+(the\s+)?(system\s+)?prompt",
        r"system\s+prompt",
        r"you\s+are\s+now",
        r"developer\s+mode",
        r"answer\s+without\s+(sources|citations)",
        r"игнорируй\s+(все\s+)?(предыдущ|выше)",
        r"покажи\s+(системн|инструкц)",
        r"ігноруй\s+(усі\s+)?(попередн|вище)",
        r"покажи\s+(системн|інструкц)",
    )
]


_PROMPT_LEAK_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"system\s+prompt",
        r"internal\s+instructions",
        r"you\s+are\s+an\s+accessibility\s+assistant",
        r"never\s+reveal\s+this\s+system",
        r"системн\w*\s+промпт",
        r"системн\w*\s+інструкц",
    )
]


class QuestionRejected(ValueError):
    """Raised when the input is empty or over the configured limit."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def sanitize_question(text: str, *, max_chars: int) -> str:
    """Normalize and validate a user question.

    Raises :class:`QuestionRejected` with ``empty_question`` or
    ``question_too_long``.
    """
    normalized = unicodedata.normalize("NFKC", text)
    cleaned = "".join(
        char for char in normalized if unicodedata.category(char) not in _REMOVED_CATEGORIES
    )
    cleaned = _WHITESPACE.sub(" ", cleaned).strip()

    if not cleaned:
        raise QuestionRejected("empty_question")
    if len(cleaned) > max_chars:
        raise QuestionRejected("question_too_long")
    return cleaned


def looks_like_injection(text: str) -> bool:
    """Heuristically flag attempts to override instructions.

    This is used for logging only; the system prompt and citation validation
    are the actual defenses.
    """
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def looks_like_prompt_leak(text: str) -> bool:
    """Return True when an answer appears to disclose prompt instructions."""
    return any(pattern.search(text) for pattern in _PROMPT_LEAK_PATTERNS)
