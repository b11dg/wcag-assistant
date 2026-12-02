"""Shared enums and data types.

Locale definitions and the core ingestion records live here. Retrieval and
chat event models will be added in later milestones.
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
