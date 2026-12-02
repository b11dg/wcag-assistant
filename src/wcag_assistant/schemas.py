"""Shared enums and data types.

Only locale definitions live here for now; chunk, retrieval and chat models
will be added in later milestones.
"""

from __future__ import annotations

from enum import StrEnum


class Locale(StrEnum):
    """Locales supported by the assistant (v1)."""

    RU = "ru"
    UK = "uk"
    EN = "en"


SUPPORTED_LOCALES: frozenset[Locale] = frozenset(Locale)
DEFAULT_LOCALE: Locale = Locale.RU
