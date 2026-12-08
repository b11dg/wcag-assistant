"""Tokenization for BM25.

The corpus is English but questions arrive in Russian and Ukrainian, and some
queries contain tokens where punctuation is meaningful. A plain ``\\w+`` split
would destroy ``4.1.2``, ``aria-live`` and ``role=dialog``; those tokens are
exactly what users search for. The pattern below keeps dots, hyphens, equals
signs and apostrophes *inside* a token, while still splitting on sentence
punctuation and whitespace.

No stemming: the corpus is small and stemmers for the three languages would
add more noise than signal in v1. Stemming is measured as an ablation in M5.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from wcag_assistant.schemas import Chunk

# ``[^\W_]`` is a Unicode-aware "word character except underscore", so Cyrillic
# letters are included without listing ranges. The connector group keeps
# ``4.1.2``, ``aria-live``, ``role=dialog`` and Ukrainian apostrophes intact.
_TOKEN_PATTERN = re.compile(r"[^\W_]+(?:[.\-='\u2019][^\W_]+)*", re.UNICODE)


def tokenize(text: str) -> list[str]:
    """Lowercase ``text`` and split it into BM25 tokens."""
    return _TOKEN_PATTERN.findall(text.lower())


def build_token_corpus(chunks: Iterable[Chunk]) -> list[dict[str, object]]:
    """Serialize the tokenized corpus next to the vector index.

    M3 loads these tokens and builds ``BM25Okapi`` on startup; keeping the
    tokenizer out of the serving path guarantees queries and documents use the
    same rules.
    """
    return [{"chunk_id": chunk.chunk_id, "tokens": tokenize(chunk.text)} for chunk in chunks]
