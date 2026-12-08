"""Prepare a user question for hybrid retrieval.

Vector search is cross-lingual already: the multilingual embedder maps RU/UA
questions onto English chunks. BM25 is not, so for non-English questions the
query is translated/normalized to English search terms (when a translator is
configured). The original question is kept for answer generation.

Success-criterion numbers are language-independent and are extracted here so
the pipeline can force the matching normative/Intent chunks into the candidate
pool.
"""

from __future__ import annotations

import re
from collections import OrderedDict
from collections.abc import Callable, Collection
from dataclasses import dataclass

from wcag_assistant.i18n.detection import detect_language
from wcag_assistant.schemas import Locale

SC_NUMBER_PATTERN = re.compile(r"\b[1-4]\.\d{1,2}\.\d{1,2}\b")


def extract_sc_numbers(text: str) -> list[str]:
    """Return unique success-criterion numbers mentioned in ``text``, in order."""
    return list(dict.fromkeys(SC_NUMBER_PATTERN.findall(text)))


@dataclass(frozen=True)
class PreparedQuery:
    """A question split into generation-language and retrieval forms."""

    original: str
    language: Locale
    bm25_query: str
    sc_ids: tuple[str, ...] = ()
    rerank_query_is_english: bool = True


class TranslationCache:
    """Small LRU cache around a translation callable.

    Translation is an LLM call in production; repeated questions (or evals that
    replay the same prompt) should not pay for it twice.
    """

    def __init__(self, translator: Callable[[str], str], maxsize: int = 1024) -> None:
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        self._translator = translator
        self._maxsize = maxsize
        self._cache: OrderedDict[str, str] = OrderedDict()
        self.hits = 0
        self.misses = 0

    def __call__(self, text: str) -> str:
        if text in self._cache:
            self.hits += 1
            self._cache.move_to_end(text)
            return self._cache[text]

        self.misses += 1
        result = self._translator(text)
        self._cache[text] = result
        if len(self._cache) > self._maxsize:
            self._cache.popitem(last=False)
        return result


def prepare_query(
    question: str,
    *,
    translator: Callable[[str], str] | None = None,
    enable_translation: bool = True,
    known_sc_ids: Collection[str] | None = None,
    language: Locale | str | None = None,
) -> PreparedQuery:
    """Detect language, extract SC numbers and build the BM25 query."""
    text = question.strip()
    locale = Locale(language) if language is not None else detect_language(text)

    sc_ids = extract_sc_numbers(text)
    if known_sc_ids is not None:
        known = set(known_sc_ids)
        sc_ids = [number for number in sc_ids if number in known]

    bm25_query = text
    translated = False
    if locale is not Locale.EN and enable_translation and translator is not None:
        bm25_query = translator(text)
        translated = True

    return PreparedQuery(
        original=question,
        language=locale,
        bm25_query=bm25_query,
        sc_ids=tuple(sc_ids),
        rerank_query_is_english=locale is Locale.EN or translated,
    )
