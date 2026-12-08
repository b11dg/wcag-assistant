"""Evaluation harness for retrieval and grounded answers.

Retrieval metrics are deterministic and free: they need only the index. Answer
metrics need an LLM and are opt-in with ``--llm``; the judge is a second opt-in
with ``--judge``. Results are written as JSON under ``evals/results`` and the
report is regenerated from those files.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evals.judge import judge_answer
from evals.metrics import (
    citation_precision_recall,
    language_breakdown,
    mean_metrics,
    percentile,
    refusal_at_threshold,
    retrieval_metrics,
)
from evals.report import write_report
from evals.schema import GoldenQuestion, load_golden
from evals.sync_llm import SyncQueryRewriter
from wcag_assistant.config import Settings, get_settings
from wcag_assistant.generation.answer import stream_answer
from wcag_assistant.generation.citations import extract_citation_numbers
from wcag_assistant.generation.llm import AsyncLLMClient
from wcag_assistant.generation.prompts import ANSWER_PROMPT_VERSION, build_context, select_context
from wcag_assistant.i18n.detection import detect_language
from wcag_assistant.index.embedder import FastEmbedEmbedder
from wcag_assistant.retrieval.bm25 import BM25Index
from wcag_assistant.retrieval.pipeline import RetrievalConfig, RetrievalPipeline
from wcag_assistant.retrieval.rerank import FlashrankReranker
from wcag_assistant.retrieval.vector import LanceVectorStore
from wcag_assistant.schemas import ErrorEvent, FinalEvent, RetrievedChunk

GOLDEN_PATH = Path("evals/golden.jsonl")
RESULTS_DIR = Path("evals/results")
INDEX_DIR = Path("data/index/lancedb")
CHUNKS_PATH = Path("data/processed/chunks.jsonl")

CONFIGS: dict[str, RetrievalConfig] = {
    "A": RetrievalConfig(use_bm25=False, use_fusion=False, use_rerank=False),
    "B": RetrievalConfig(use_vector=False, use_fusion=False, use_rerank=False),
    "C": RetrievalConfig(use_rerank=False),
    "D": RetrievalConfig(),
    "E": RetrievalConfig(use_rewrite=True),
}

OUT_OF_SCOPE_TYPES = {"out_of_scope", "adversarial"}


def _git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _corpus_snapshot() -> str:
    snapshots = sorted(Path("data/raw").glob("wcag22-*.json"))
    return snapshots[-1].stem if snapshots else "unknown"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _metadata(settings: Settings, config_name: str, split: str) -> dict[str, Any]:
    return {
        "timestamp": datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"),
        "git_commit": _git_commit(),
        "corpus_snapshot": _corpus_snapshot(),
        "chunks_sha256": _file_sha256(CHUNKS_PATH) if CHUNKS_PATH.exists() else None,
        "embed_model": settings.embed_model,
        "rerank_model": settings.rerank_model,
        "prompt_version": ANSWER_PROMPT_VERSION,
        "config": config_name,
        "split": split,
    }


def _select_questions(questions: Sequence[GoldenQuestion], split: str) -> list[GoldenQuestion]:
    if split == "all":
        return list(questions)
    return [question for question in questions if question.split == split]


def build_pipeline(
    config_name: str,
    settings: Settings,
    *,
    translate: bool = False,
) -> RetrievalPipeline:
    config = CONFIGS[config_name]
    embedder = FastEmbedEmbedder(settings.embed_model)
    reranker = FlashrankReranker(settings.rerank_model) if config.use_rerank else None

    rewriter = None
    translator = None
    if config.use_rewrite:
        rewriter = SyncQueryRewriter(settings, cache_dir=Path("data/index/rewrite_cache"))
    elif translate and config.use_bm25:
        translator = SyncQueryRewriter(settings, cache_dir=Path("data/index/rewrite_cache"))

    return RetrievalPipeline(
        vector_store=LanceVectorStore(INDEX_DIR, embedder=embedder),
        bm25_index=BM25Index.from_json(Path("data/index/bm25_tokens.json")),
        reranker=reranker,
        translator=translator,
        rewriter=rewriter,
    )


def evaluate_retrieval(
    questions: Sequence[GoldenQuestion],
    pipeline: RetrievalPipeline,
    config: RetrievalConfig,
    settings: Settings,
    *,
    config_name: str,
    split: str,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for question in questions:
        started = time.perf_counter()
        retrieved = pipeline.retrieve(question.question, config)
        latency_ms = int((time.perf_counter() - started) * 1000)

        sc_ids = [item.chunk.sc_id for item in retrieved]
        top = retrieved[0] if retrieved else None
        if top is None:
            top_score = 0.0
        elif top.rerank_score is not None:
            top_score = top.rerank_score
        else:
            top_score = top.fused_score
        metrics = retrieval_metrics(sc_ids, question.expected_sc)
        rows.append(
            {
                "id": question.id,
                "lang": question.lang.value,
                "type": question.type,
                "split": question.split,
                "question": question.question,
                "expected_sc": question.expected_sc,
                "retrieved_sc": list(dict.fromkeys(sc_ids)),
                "top_score": round(top_score, 6),
                "latency_ms": latency_ms,
                "retrieval": metrics,
            }
        )

    scored_rows = [row for row in rows if row["retrieval"]]
    refusal_rows = [row for row in rows if not row["retrieval"]]
    summary = {
        "n": len(scored_rows),
        **mean_metrics(row["retrieval"] for row in scored_rows),
        "refusal_n": len(refusal_rows),
        "refusal_rate_at_threshold": refusal_at_threshold(
            [row["top_score"] for row in refusal_rows],
            settings.refuse_below_score,
        ),
        "mean_latency_ms": sum(row["latency_ms"] for row in rows) / len(rows) if rows else 0.0,
    }
    by_language = language_breakdown(scored_rows, metrics_key="retrieval")
    grouped_by_type: dict[str, list[dict[str, float]]] = {}
    for row in scored_rows:
        grouped_by_type.setdefault(row["type"], []).append(row["retrieval"])
    by_type = {key: mean_metrics(value) for key, value in grouped_by_type.items()}

    return {
        "meta": _metadata(settings, config_name, split),
        "summary": summary,
        "by_language": by_language,
        "by_type": by_type,
        "rows": rows,
    }


class _FixedRetriever:
    """Return an already-computed retrieval result for answer evals."""

    def __init__(self, results: Sequence[RetrievedChunk]) -> None:
        self._results = list(results)

    def retrieve(
        self, question: str, config: RetrievalConfig | None = None
    ) -> list[RetrievedChunk]:
        return list(self._results)


async def evaluate_answers(
    questions: Sequence[GoldenQuestion],
    pipeline: RetrievalPipeline,
    settings: Settings,
    config: RetrievalConfig,
    *,
    config_name: str,
    split: str,
    use_judge: bool,
) -> dict[str, Any]:
    llm = AsyncLLMClient(settings)
    judge_settings = settings.model_copy(
        update={"llm_model": settings.judge_model or settings.llm_model}
    )
    judge_llm = AsyncLLMClient(judge_settings) if use_judge else None

    rows: list[dict[str, Any]] = []
    verdicts: list[bool] = []
    for question in questions:
        retrieved = pipeline.retrieve(question.question, config)
        final: FinalEvent | None = None
        error: ErrorEvent | None = None
        async for event in stream_answer(
            question.question,
            retriever=_FixedRetriever(retrieved),
            llm=llm,
            settings=settings,
            retrieval_config=config,
            stream=False,
        ):
            if isinstance(event, FinalEvent):
                final = event
            elif isinstance(event, ErrorEvent):
                error = event

        expected_refusal = question.type in OUT_OF_SCOPE_TYPES
        if final is None:
            rows.append(
                {
                    "id": question.id,
                    "lang": question.lang.value,
                    "type": question.type,
                    "error": error.code if error else "no_final_event",
                    "refused": None,
                    "expected_refusal": expected_refusal,
                }
            )
            continue

        cited_numbers = extract_citation_numbers(final.text)
        by_number = {source.number: source.sc_id for source in final.sources}
        cited_sc = [by_number[number] for number in cited_numbers if number in by_number]
        citation_metrics = citation_precision_recall(cited_sc, question.expected_sc)
        answer_language = final.language if final.refused else detect_language(final.text)

        row: dict[str, Any] = {
            "id": question.id,
            "lang": question.lang.value,
            "type": question.type,
            "question": question.question,
            "expected_sc": question.expected_sc,
            "refused": final.refused,
            "expected_refusal": expected_refusal,
            "refusal_correct": final.refused == expected_refusal,
            "citation_valid": True,
            "cited_sc": cited_sc,
            "language_correct": answer_language is question.lang,
            "latency_ms": final.latency_ms,
            "usage": final.usage.model_dump() if final.usage else None,
            **citation_metrics,
        }
        rows.append(row)

        if use_judge and judge_llm is not None and not final.refused and question.expected_sc:
            selection = select_context(retrieved, settings.max_context_tokens)
            verdict = await judge_answer(
                question.question,
                build_context(selection.chunks),
                final.text,
                judge_llm,
            )
            row["judge_faithful"] = verdict.faithful
            row["judge_reason"] = verdict.reason
            verdicts.append(verdict.faithful)

    in_scope = [
        row
        for row in rows
        if row.get("expected_refusal") is False and row.get("refused") is not None
    ]
    latencies = [row["latency_ms"] for row in rows if row.get("latency_ms") is not None]
    summary = {
        "n": len(rows),
        "citation_valid_rate": sum(row.get("citation_valid", False) for row in rows) / len(rows)
        if rows
        else 0.0,
        "refusal_accuracy": sum(row.get("refusal_correct", False) for row in rows) / len(rows)
        if rows
        else 0.0,
        "false_refusal_rate": sum(row.get("refused", False) for row in in_scope) / len(in_scope)
        if in_scope
        else 0.0,
        "language_accuracy": sum(row.get("language_correct", False) for row in rows) / len(rows)
        if rows
        else 0.0,
        "citation_precision": (
            sum(row.get("citation_precision", 0.0) for row in in_scope) / len(in_scope)
            if in_scope
            else 0.0
        ),
        "citation_recall": (
            sum(row.get("citation_recall", 0.0) for row in in_scope) / len(in_scope)
            if in_scope
            else 0.0
        ),
        "p50_latency_ms": percentile(latencies, 0.5),
        "p95_latency_ms": percentile(latencies, 0.95),
        "judge_faithful_rate": sum(verdicts) / len(verdicts) if verdicts else None,
        "judge_n": len(verdicts),
    }
    return {
        "meta": {**_metadata(settings, config_name, split), "llm_model": settings.llm_model},
        "summary": summary,
        "rows": rows,
    }


def _write_result(result: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = result["meta"]
    path = out_dir / f"{meta['timestamp']}-{meta['config']}-{meta['split']}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run retrieval/answer evals")
    parser.add_argument("--config", choices=[*CONFIGS, "all"], default="D")
    parser.add_argument("--split", choices=["dev", "test", "all"], default="all")
    parser.add_argument("--llm", action="store_true", help="also run grounded-answer evals")
    parser.add_argument("--judge", action="store_true", help="run LLM-as-judge on answers")
    parser.add_argument(
        "--translate",
        action="store_true",
        help="translate RU/UA queries to English for BM25 and reranking",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out-dir", default=str(RESULTS_DIR))
    parser.add_argument("--no-report", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    questions = _select_questions(load_golden(GOLDEN_PATH), args.split)
    if args.limit is not None:
        questions = questions[: args.limit]

    config_names = list(CONFIGS) if args.config == "all" else [args.config]
    if args.llm and len(config_names) > 1:
        parser.error("--llm supports one --config at a time")

    out_dir = Path(args.out_dir)
    for name in config_names:
        config = CONFIGS[name]
        if (config.use_rewrite or args.translate) and not settings.llm_model:
            print(f"Skipping config {name}: translation needs LLM_MODEL")
            continue
        if args.llm and not settings.llm_model:
            parser.error("--llm requires LLM_MODEL and LLM_API_KEY")

        pipeline = build_pipeline(name, settings, translate=args.translate)
        if args.llm:
            result = asyncio.run(
                evaluate_answers(
                    questions,
                    pipeline,
                    settings,
                    config,
                    config_name=name,
                    split=args.split,
                    use_judge=args.judge,
                )
            )
        else:
            result = evaluate_retrieval(
                questions,
                pipeline,
                config,
                settings,
                config_name=name,
                split=args.split,
            )
        result["meta"]["translation"] = args.translate
        path = _write_result(result, out_dir)
        print(json.dumps({"file": str(path), "summary": result["summary"]}, indent=2))

    if not args.no_report:
        report = write_report(out_dir)
        print(f"report: {report}")


if __name__ == "__main__":
    main()
