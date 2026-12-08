"""Chunking ablations C0-C3.

Each non-baseline variant rebuilds the corpus and the vector index, then runs
the same deterministic retrieval metrics on the dev split. LLM answer metrics
are intentionally not part of this script (they need a paid provider).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from evals.run_evals import CONFIGS, _select_questions, evaluate_retrieval
from evals.schema import load_golden
from wcag_assistant.config import get_settings
from wcag_assistant.index.build import build_index
from wcag_assistant.index.embedder import FastEmbedEmbedder
from wcag_assistant.ingest.chunk import ChunkingConfig, build_chunks, write_chunks
from wcag_assistant.ingest.parse_understanding import load_understanding
from wcag_assistant.ingest.parse_wcag import load_wcag, parse_criteria
from wcag_assistant.retrieval.bm25 import BM25Index
from wcag_assistant.retrieval.pipeline import RetrievalPipeline
from wcag_assistant.retrieval.vector import LanceVectorStore

VARIANTS: dict[str, ChunkingConfig] = {
    "C0": ChunkingConfig(),
    "C1": ChunkingConfig(overlap=40),
    "C2": ChunkingConfig(max_tokens=120, parent_expansion=True),
    "C3": ChunkingConfig(contextual_prefix=True),
}

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
ABLATION_DIR = Path("data/index/ablations")
DEFAULT_INDEX = Path("data/index/lancedb")


def _snapshot_chunks(config: ChunkingConfig):
    snapshot = sorted(RAW_DIR.glob("wcag22-*.json"))[-1]
    manifest = json.loads((RAW_DIR / "understanding_manifest.json").read_text(encoding="utf-8"))
    criteria = parse_criteria(load_wcag(snapshot))
    understanding = {}
    for criterion in criteria:
        entry = manifest["understanding"].get(criterion.slug)
        if entry is not None:
            understanding[criterion.num] = load_understanding(RAW_DIR / entry["path"])
    return build_chunks(criteria, understanding, config)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _pipeline(index_dir: Path, settings) -> RetrievalPipeline:
    embedder = FastEmbedEmbedder(settings.embed_model)
    return RetrievalPipeline(
        vector_store=LanceVectorStore(index_dir, embedder=embedder),
        bm25_index=BM25Index.from_json(index_dir.parent / "bm25_tokens.json"),
        reranker=None,
    )


def run_variant(variant: str, split: str, rebuild: bool) -> dict:
    settings = get_settings()
    config = CONFIGS["C"]
    chunking = VARIANTS[variant]

    if variant == "C0":
        index_dir = DEFAULT_INDEX
        chunks_path = PROCESSED_DIR / "chunks.jsonl"
    else:
        index_dir = ABLATION_DIR / variant / "lancedb"
        chunks_path = PROCESSED_DIR / f"chunks-{variant}.jsonl"

    if index_dir.exists() and chunks_path.exists() and not rebuild:
        chunk_count = sum(1 for _ in chunks_path.open(encoding="utf-8"))
    else:
        chunks = _snapshot_chunks(chunking)
        write_chunks(chunks, chunks_path)
        build_index(
            chunks_path=chunks_path,
            index_dir=index_dir,
            embedder=FastEmbedEmbedder(settings.embed_model),
        )
        chunk_count = len(chunks)

    if chunking.parent_expansion:
        from dataclasses import replace

        config = replace(config, parent_expansion=True)

    pipeline = _pipeline(index_dir, settings)
    questions = _select_questions(load_golden(), split)
    result = evaluate_retrieval(
        questions,
        pipeline,
        config,
        settings,
        config_name=f"chunk-{variant}",
        split=split,
    )
    result["meta"]["chunking"] = {
        "variant": variant,
        "config": asdict(chunking),
        "chunks": chunk_count,
        "chunks_sha256": _sha256(chunks_path),
        "index_dir": str(index_dir),
    }
    path = (
        Path("evals/results")
        / f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-chunk-{variant}-{split}.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"file": str(path), "summary": result["summary"], "chunking": result["meta"]["chunking"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run chunking ablations")
    parser.add_argument("--variant", choices=[*VARIANTS, "all"], default="all")
    parser.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()

    variants = list(VARIANTS) if args.variant == "all" else [args.variant]
    for variant in variants:
        started = time.perf_counter()
        outcome = run_variant(variant, args.split, args.rebuild)
        outcome["seconds"] = round(time.perf_counter() - started, 1)
        print(json.dumps(outcome, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
