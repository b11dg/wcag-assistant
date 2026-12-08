"""Citation parsing and validation.

The model numbers retrieved chunks ``[1] .. [N]``. A marker outside that range
is a failure: it would let the answer point at a source that was never given.
The final answer is sanitized by dropping such markers, and a non-refusal
answer with no valid marker triggers one retry in :mod:`answer`.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from wcag_assistant.i18n.strings import REFUSAL_MESSAGES
from wcag_assistant.schemas import RetrievedChunk, Source

CITATION_PATTERN = re.compile(r"\[(\d+)\]")


@dataclass(frozen=True)
class CitationValidation:
    """Result of checking an answer against the provided sources."""

    text: str
    cited_numbers: tuple[int, ...]
    invalid_numbers: tuple[int, ...]
    has_valid_citation: bool
    is_refusal: bool

    @property
    def is_valid(self) -> bool:
        """A refusal is valid; otherwise at least one valid citation is required."""
        return self.is_refusal or self.has_valid_citation


def extract_citation_numbers(text: str) -> list[int]:
    """Return citation numbers in order of first appearance."""
    return list(dict.fromkeys(int(match) for match in CITATION_PATTERN.findall(text)))


def is_refusal_text(text: str) -> bool:
    normalized = " ".join(text.split()).casefold()
    return any(
        normalized == " ".join(message.split()).casefold() for message in REFUSAL_MESSAGES.values()
    )


def _strip_invalid_citations(text: str, valid_numbers: set[int]) -> str:
    def replace(match: re.Match[str]) -> str:
        return match.group(0) if int(match.group(1)) in valid_numbers else ""

    cleaned = CITATION_PATTERN.sub(replace, text)
    return re.sub(r"[ \t]{2,}", " ", cleaned).strip()


def validate_answer(text: str, sources: Sequence[Source]) -> CitationValidation:
    """Validate markers, drop out-of-range ones and report what was cited."""
    valid_numbers = {source.number for source in sources}
    numbers = extract_citation_numbers(text)
    cited = tuple(number for number in numbers if number in valid_numbers)
    invalid = tuple(number for number in numbers if number not in valid_numbers)

    return CitationValidation(
        text=_strip_invalid_citations(text, valid_numbers),
        cited_numbers=cited,
        invalid_numbers=invalid,
        has_valid_citation=bool(cited),
        is_refusal=is_refusal_text(text),
    )


def build_sources(chunks: Sequence[RetrievedChunk]) -> list[Source]:
    """Number the selected context chunks 1..N for prompts and the UI."""
    return [
        Source(
            number=index,
            chunk_id=item.chunk.chunk_id,
            sc_id=item.chunk.sc_id,
            sc_title=item.chunk.sc_title,
            level=item.chunk.level,
            section=item.chunk.section,
            url=item.chunk.url_tr,
            url_understanding=item.chunk.url_understanding,
        )
        for index, item in enumerate(chunks, start=1)
    ]
