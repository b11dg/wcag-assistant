"""Regenerate ``evals/REPORT.md`` from the JSON files in ``evals/results``."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

REPORT_PATH = Path("evals/REPORT.md")


def _fmt(value: float | None, digits: int = 3) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def _load(results_dir: Path) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for path in sorted(results_dir.glob("*.json")):
        try:
            results.append(json.loads(path.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    return results


def _latest(results: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    newest: dict[tuple[str, str, bool, bool], dict[str, Any]] = {}
    for result in results:
        meta = result.get("meta", {})
        is_answer = "citation_valid_rate" in result.get("summary", {})
        translated = bool(meta.get("translation"))
        key = (str(meta.get("config")), str(meta.get("split")), is_answer, translated)
        current = newest.get(key)
        if current is None or str(meta.get("timestamp")) > str(current["meta"].get("timestamp")):
            newest[key] = result
    return list(newest.values())


def _retrieval_table(results: list[dict[str, Any]]) -> str:
    rows = [
        result
        for result in results
        if "hit@5" in result.get("summary", {}) and "chunking" not in result["meta"]
    ]
    rows.sort(
        key=lambda result: (
            bool(result["meta"].get("translation")),
            str(result["meta"].get("config")),
            str(result["meta"].get("split")),
        )
    )
    lines = [
        "| Config | Translate | Split | n | hit@5 | recall@5 | MRR | refusal rate |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for result in rows:
        summary = result["summary"]
        lines.append(
            "| {config} | {translate} | {split} | {n} | {hit} | {recall} | {mrr} | "
            "{refusal} |".format(
                config=result["meta"].get("config"),
                translate="yes" if result["meta"].get("translation") else "no",
                split=result["meta"].get("split"),
                n=summary.get("n", 0),
                hit=_fmt(summary.get("hit@5")),
                recall=_fmt(summary.get("recall@5")),
                mrr=_fmt(summary.get("mrr")),
                refusal=_fmt(summary.get("refusal_rate_at_threshold")),
            )
        )
    return "\n".join(lines) if len(lines) > 2 else "_No retrieval results yet._"


def _language_table(results: list[dict[str, Any]]) -> str:
    base = [
        result
        for result in results
        if "hit@5" in result.get("summary", {}) and "chunking" not in result["meta"]
    ]
    candidates = [
        result
        for result in base
        if result["meta"].get("config") == "D" and not result["meta"].get("translation")
    ]
    preferred = [result for result in candidates if result["meta"].get("split") == "test"]
    candidates = preferred or candidates or base
    if not candidates:
        return "_No retrieval results yet._"

    result = max(candidates, key=lambda item: str(item["meta"].get("timestamp")))
    lines = [
        f"Config {result['meta'].get('config')}, split `{result['meta'].get('split')}`:",
        "",
        "| Language | n | hit@5 | recall@5 | MRR |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for language, metrics in sorted(result.get("by_language", {}).items()):
        lines.append(
            f"| {language} | — | {_fmt(metrics.get('hit@5'))} | "
            f"{_fmt(metrics.get('recall@5'))} | {_fmt(metrics.get('mrr'))} |"
        )
    return "\n".join(lines)


def _answer_table(results: list[dict[str, Any]]) -> str:
    rows = [result for result in results if "citation_valid_rate" in result.get("summary", {})]
    if not rows:
        return "_No answer-eval results yet._"
    lines = [
        "| Config | n | citation valid | refusal acc | false refusal | lang acc | "
        "citation P | citation R | p50 ms | p95 ms | judge faithful |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for result in rows:
        s = result["summary"]
        lines.append(
            f"| {result['meta'].get('config')} | {s.get('n', 0)} | "
            f"{_fmt(s.get('citation_valid_rate'))} | {_fmt(s.get('refusal_accuracy'))} | "
            f"{_fmt(s.get('false_refusal_rate'))} | {_fmt(s.get('language_accuracy'))} | "
            f"{_fmt(s.get('citation_precision'))} | {_fmt(s.get('citation_recall'))} | "
            f"{s.get('p50_latency_ms', 0):.0f} | {s.get('p95_latency_ms', 0):.0f} | "
            f"{_fmt(s.get('judge_faithful_rate'))} |"
        )
    return "\n".join(lines)


def _chunking_table(results: list[dict[str, Any]]) -> str:
    rows = [result for result in results if "chunking" in result.get("meta", {})]
    if not rows:
        return "_Not run yet._"
    rows.sort(key=lambda result: str(result["meta"]["chunking"].get("variant")))
    lines = [
        "| Variant | Chunks | Split | hit@5 | recall@5 | MRR | mean latency ms |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for result in rows:
        summary = result["summary"]
        chunking = result["meta"]["chunking"]
        lines.append(
            f"| {chunking.get('variant')} | {chunking.get('chunks', 0)} | "
            f"{result['meta'].get('split')} | {_fmt(summary.get('hit@5'))} | "
            f"{_fmt(summary.get('recall@5'))} | {_fmt(summary.get('mrr'))} | "
            f"{summary.get('mean_latency_ms', 0):.0f} |"
        )
    return "\n".join(lines)


def _findings(results: list[dict[str, Any]]) -> str:
    retrieval = [result for result in results if "hit@5" in result.get("summary", {})]
    if not retrieval:
        return "_No findings yet._"

    base = [result for result in retrieval if not result["meta"].get("translation")]
    full = [result for result in base if result["meta"].get("split") == "all"]
    pool = full or base or retrieval
    best = max(pool, key=lambda result: result["summary"].get("hit@5", 0.0))
    by_config = {result["meta"].get("config"): result for result in pool}
    lines = [
        f"- Best configuration on `{best['meta'].get('split')}`: **{best['meta'].get('config')}** "
        f"(hit@5 = {_fmt(best['summary'].get('hit@5'))}, "
        f"MRR = {_fmt(best['summary'].get('mrr'))})."
    ]
    for name in ("C", "D"):
        if name in by_config:
            result = by_config[name]
            lines.append(
                f"- Config {name} on `{result['meta'].get('split')}`: hit@5 = "
                f"{_fmt(result['summary'].get('hit@5'))}, recall@5 = "
                f"{_fmt(result['summary'].get('recall@5'))}."
            )
    test_d = next(
        (
            result
            for result in base
            if result["meta"].get("config") == "D" and result["meta"].get("split") == "test"
        ),
        None,
    )
    if test_d:
        lines.append(
            f"- Config D test-split confirmation: hit@5 = {_fmt(test_d['summary'].get('hit@5'))}."
        )

    lang_result = test_d or by_config.get("D")
    if lang_result and lang_result.get("by_language"):
        worst = min(lang_result["by_language"].items(), key=lambda item: item[1].get("hit@5", 0.0))
        lines.append(
            f"- Config D lowest language hit@5 on `{lang_result['meta'].get('split')}`: "
            f"`{worst[0]}` = {_fmt(worst[1].get('hit@5'))}."
        )
    chunkings = [result for result in retrieval if "chunking" in result.get("meta", {})]
    if chunkings:
        best_chunk = max(chunkings, key=lambda result: result["summary"].get("hit@5", 0.0))
        baseline = next(
            (result for result in chunkings if result["meta"]["chunking"].get("variant") == "C0"),
            None,
        )
        gain = best_chunk["summary"].get("hit@5", 0.0) - (
            baseline["summary"].get("hit@5", 0.0) if baseline else 0.0
        )
        lines.append(
            f"- Best chunking variant: **{best_chunk['meta']['chunking'].get('variant')}** "
            f"(hit@5 = {_fmt(best_chunk['summary'].get('hit@5'))}, "
            f"gain vs C0 = {gain:+.3f})."
        )
        if gain < 0.02:
            lines.append("- Chunking gain is below 0.02, so C0 remains the default.")
    lines.append(
        "- Golden labels are a draft: every `expected_sc` still needs owner review before "
        "the numbers are treated as ground truth."
    )
    return "\n".join(lines)


def _analysis() -> str:
    path = Path("evals/ANALYSIS.md")
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return "_No analysis file yet._"


def write_report(
    results_dir: Path | str = Path("evals/results"),
    path: Path | str = REPORT_PATH,
) -> Path:
    results = _latest(_load(Path(results_dir)))
    retrieval = [result for result in results if "hit@5" in result.get("summary", {})]
    meta = retrieval[0]["meta"] if retrieval else (results[0]["meta"] if results else {})

    content = "\n".join(
        [
            "# Evaluation report",
            "",
            "Generated from `evals/results/*.json` by `evals/report.py`.",
            "",
            "## Run metadata",
            "",
            f"- Corpus snapshot: `{meta.get('corpus_snapshot', 'unknown')}`",
            f"- Embedding model: `{meta.get('embed_model', 'unknown')}`",
            f"- Rerank model: `{meta.get('rerank_model', 'unknown')}`",
            f"- Prompt version: `{meta.get('prompt_version', 'unknown')}`",
            f"- Git commit: `{meta.get('git_commit', 'unknown')}`",
            "",
            "## Retrieval configurations",
            "",
            "A = vector only, B = BM25 only, C = hybrid RRF, D = hybrid + rerank, "
            "E = D + query rewrite.",
            "",
            _retrieval_table(retrieval),
            "",
            "## By language",
            "",
            _language_table(retrieval),
            "",
            "## Answer metrics",
            "",
            _answer_table(results),
            "",
            "## Findings",
            "",
            _findings(retrieval),
            "",
            "## Analysis",
            "",
            _analysis(),
            "",
            "## Chunking ablations",
            "",
            _chunking_table(results),
            "",
        ]
    )
    target = Path(path)
    target.write_text(content, encoding="utf-8")
    return target
