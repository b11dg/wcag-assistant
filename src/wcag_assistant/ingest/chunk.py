"""Turn parsed W3C records into retrieval chunks.

Default strategy is structural and overlap-free: one chunk for the normative
criterion text, one per top-level Understanding section, and long sections are
split on paragraph/list boundaries while repeating the self-describing prefix.
``ChunkingConfig`` keeps the size/overlap parameters explicit so the M5
ablations can reuse the same code later.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from wcag_assistant.schemas import Chunk, SuccessCriterion, UnderstandingSection

SECTION_LABELS = {
    "brief": "Brief",
    "intent": "Intent",
    "benefits": "Benefits",
    "examples": "Examples",
    "resources": "Related resources",
    "techniques": "Techniques",
}


@dataclass(frozen=True)
class ChunkingConfig:
    """Chunking parameters; ``overlap`` is kept for the M5 ablation."""

    strategy: str = "structural"
    max_tokens: int = 400
    overlap: int = 0
    parent_expansion: bool = False
    contextual_prefix: bool = False


def approx_tokens(text: str) -> int:
    """Approximate token count without a model tokenizer.

    Three and a half characters per token is a conservative English estimate;
    unlike a naive ``len / 4`` it leaves headroom for the embedding model's
    512-token limit and the instruction prefix. M2 can swap in the model's own
    tokenizer without changing the chunking API.
    """
    return max(1, math.ceil(len(text) / 3.5))


def _split_oversized(unit: str, max_tokens: int) -> list[str]:
    if approx_tokens(unit) <= max_tokens:
        return [unit]

    lines = [line for line in unit.split("\n") if line.strip()]
    if len(lines) > 1:
        return _pack(lines, max_tokens)

    sentences = [part for part in re.split(r"(?<=[.!?])\s+", unit) if part.strip()]
    if len(sentences) > 1:
        return _pack(sentences, max_tokens)

    chunk_chars = max(1, max_tokens * 4)
    return [unit[start : start + chunk_chars] for start in range(0, len(unit), chunk_chars)]


def _pack(parts: list[str], max_tokens: int) -> list[str]:
    packed: list[str] = []
    current: list[str] = []

    for part in parts:
        candidate = "\n".join([*current, part]).strip()
        if current and approx_tokens(candidate) > max_tokens:
            packed.append("\n".join(current).strip())
            current = [part]
        else:
            current.append(part)
    if current:
        packed.append("\n".join(current).strip())

    result: list[str] = []
    for chunk in packed:
        if approx_tokens(chunk) > max_tokens:
            result.extend(_split_oversized(chunk, max_tokens))
        elif chunk:
            result.append(chunk)
    return result


def split_text(text: str, config: ChunkingConfig) -> list[str]:
    """Split text into chunks of at most ``config.max_tokens`` (approximate)."""
    units = [unit.strip() for unit in re.split(r"\n\s*\n", text) if unit.strip()]
    expanded: list[str] = []
    for unit in units:
        expanded.extend(_split_oversized(unit, config.max_tokens))

    chunks = _pack(expanded, config.max_tokens)

    if config.overlap > 0 and len(chunks) > 1:
        overlapped: list[str] = []
        previous: list[str] = []
        for chunk in chunks:
            merged = "\n".join([*previous, chunk]).strip() if previous else chunk
            overlapped.append(merged)
            previous = merged.split()[-config.overlap :]
        chunks = overlapped

    return [chunk for chunk in chunks if chunk.strip()]


def _prefix(criterion: SuccessCriterion, section: str) -> str:
    return f"{criterion.num} {criterion.handle} ({criterion.level}) / {section}"


def build_chunks(
    criteria: list[SuccessCriterion],
    understanding_by_num: dict[str, list[UnderstandingSection]],
    config: ChunkingConfig | None = None,
) -> list[Chunk]:
    """Build normative and Understanding chunks for all criteria."""
    config = config or ChunkingConfig()
    chunks: list[Chunk] = []

    for criterion in criteria:
        context_prefix = (
            f"{criterion.principle} / {criterion.guideline}. " if config.contextual_prefix else ""
        )
        normative_prefix = _prefix(criterion, "Normative text")
        for index, part in enumerate(split_text(criterion.normative_text, config)):
            chunks.append(
                Chunk(
                    chunk_id=f"{criterion.num}#normative#{index}",
                    parent_id=criterion.num,
                    sc_id=criterion.num,
                    sc_title=criterion.handle,
                    level=criterion.level,
                    principle=criterion.principle,
                    guideline=criterion.guideline,
                    section="Normative",
                    type="normative",
                    url_tr=criterion.url_tr,
                    url_understanding=criterion.url_understanding,
                    text=f"{context_prefix}{normative_prefix}\n\n{part}".strip(),
                )
            )

        for section in understanding_by_num.get(criterion.num, []):
            label = SECTION_LABELS.get(section.section, section.heading or section.section)
            section_prefix = _prefix(criterion, label)
            for index, part in enumerate(split_text(section.text, config)):
                chunks.append(
                    Chunk(
                        chunk_id=f"{criterion.num}#{section.section}#{index}",
                        parent_id=f"{criterion.num}#{section.section}",
                        sc_id=criterion.num,
                        sc_title=criterion.handle,
                        level=criterion.level,
                        principle=criterion.principle,
                        guideline=criterion.guideline,
                        section=label,
                        type="understanding",
                        url_tr=criterion.url_tr,
                        url_understanding=criterion.url_understanding,
                        text=f"{context_prefix}{section_prefix}\n\n{part}".strip(),
                    )
                )

    return chunks


def chunk_stats(chunks: list[Chunk]) -> dict:
    """Aggregate counts and approximate token-length distribution."""
    tokens = [approx_tokens(chunk.text) for chunk in chunks]
    buckets = Counter(
        "0-100"
        if value <= 100
        else "101-200"
        if value <= 200
        else "201-300"
        if value <= 300
        else "301-400"
        if value <= 400
        else "401+"
        for value in tokens
    )
    return {
        "total": len(chunks),
        "by_type": dict(Counter(chunk.type for chunk in chunks)),
        "by_level": dict(Counter(chunk.level for chunk in chunks)),
        "tokens": {
            "min": min(tokens) if tokens else 0,
            "max": max(tokens) if tokens else 0,
            "avg": round(sum(tokens) / len(tokens), 1) if tokens else 0,
        },
        "token_histogram": dict(sorted(buckets.items())),
        "unique_chunk_ids": len({chunk.chunk_id for chunk in chunks}),
    }


def write_chunks(chunks: list[Chunk], path: Path | str) -> None:
    """Write chunks as JSON Lines."""
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(chunk.model_dump_json() + "\n")
