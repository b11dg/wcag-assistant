"""Shared enums and data types.

Locale definitions, corpus records and retrieved-chunk results live here. Chat
event and source models are added with the API milestone.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel


class Locale(StrEnum):
    """Locales supported by the assistant (v1).

    ``ua`` is the project's internal locale key for Ukrainian. For the HTML
    ``lang`` attribute the BCP-47 tag is ``uk`` (see :attr:`html_lang`).
    """

    RU = "ru"
    UA = "ua"
    EN = "en"

    @property
    def html_lang(self) -> str:
        """BCP-47 tag used in the HTML ``lang`` attribute."""
        return "uk" if self is Locale.UA else self.value


SUPPORTED_LOCALES: frozenset[Locale] = frozenset(Locale)
DEFAULT_LOCALE: Locale = Locale.RU

Level = Literal["A", "AA", "AAA"]
ChunkType = Literal["normative", "understanding"]


class SuccessCriterion(BaseModel):
    """One current WCAG 2.2 success criterion."""

    num: str
    handle: str
    level: Level
    principle: str
    guideline: str
    versions: list[str]
    version_introduced: str
    slug: str
    normative_text: str
    url_tr: str
    url_understanding: str


class UnderstandingSection(BaseModel):
    """A top-level section of an Understanding page."""

    section: str
    heading: str
    text: str


class Chunk(BaseModel):
    """A retrievable unit of the corpus."""

    chunk_id: str
    parent_id: str
    sc_id: str
    sc_title: str
    level: Level
    principle: str
    guideline: str
    section: str
    type: ChunkType
    url_tr: str
    url_understanding: str
    text: str


class RetrievedChunk(BaseModel):
    """A chunk plus the score/rank it received at each retrieval stage.

    ``vector_rank`` and ``bm25_rank`` are 1-based positions in the respective
    candidate lists, or ``None`` when the ranker did not return the chunk (for
    example, a criterion forced in by its number). Keeping every stage makes
    retrieval debuggable and feeds the sources panel in the UI.
    """

    chunk: Chunk
    vector_rank: int | None = None
    bm25_rank: int | None = None
    fused_score: float = 0.0
    rerank_score: float | None = None
