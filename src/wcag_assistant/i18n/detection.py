"""Cheap script-based language detection for RU/UA/EN.

The assistant only supports three languages, and only Russian and Ukrainian
share a script, so a full language-ID model would be overkill. A few letters
that exist in only one of the two alphabets are strong enough signals for v1.
Questions with no Cyrillic are treated as English.
"""

from __future__ import annotations

from wcag_assistant.schemas import Locale

_UKRAINIAN_MARKERS = frozenset("\u0456\u0457\u0454\u0491\u0406\u0407\u0404\u0490")
_RUSSIAN_MARKERS = frozenset("\u044b\u044d\u0451\u044a\u042b\u042d\u0401\u042a")


def detect_language(text: str) -> Locale:
    """Return the most likely supported locale for ``text``."""
    has_cyrillic = any("\u0400" <= char <= "\u04ff" for char in text)
    if not has_cyrillic:
        return Locale.EN

    chars = set(text)
    if chars & _UKRAINIAN_MARKERS:
        return Locale.UA
    if chars & _RUSSIAN_MARKERS:
        return Locale.RU

    # Both languages can be written without distinguishing letters; default to
    # Russian because it is the configured default locale.
    return Locale.RU
