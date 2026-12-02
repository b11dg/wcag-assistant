"""Shared enums and data types.

Only locale definitions live here for now; chunk, retrieval and chat models
will be added in later milestones.
"""

from __future__ import annotations

from enum import StrEnum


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
