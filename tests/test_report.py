"""Tests for report generation from result JSON files."""

from __future__ import annotations

import json
from pathlib import Path

from evals.report import write_report


def _retrieval_result(config: str, split: str, timestamp: str) -> dict:
    return {
        "meta": {
            "config": config,
            "split": split,
            "timestamp": timestamp,
            "corpus_snapshot": "wcag22-test",
            "embed_model": "embed",
            "rerank_model": "rerank",
            "prompt_version": "v1",
            "git_commit": "abc123",
        },
        "summary": {
            "n": 10,
            "hit@5": 0.8,
            "recall@5": 0.7,
            "mrr": 0.6,
            "refusal_rate_at_threshold": 0.5,
        },
        "by_language": {"ru": {"hit@5": 0.9, "recall@5": 0.8, "mrr": 0.7}},
        "rows": [],
    }


def test_writes_tables_and_findings(tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    results_dir.mkdir()
    (results_dir / "a.json").write_text(
        json.dumps(_retrieval_result("D", "test", "20260101T000000Z")),
        encoding="utf-8",
    )
    (results_dir / "b.json").write_text(
        json.dumps(_retrieval_result("C", "test", "20260101T000001Z")),
        encoding="utf-8",
    )

    report = write_report(results_dir, tmp_path / "REPORT.md").read_text(encoding="utf-8")

    assert "# Evaluation report" in report
    assert "| D | no / нет | test |" in report
    assert "| C | no / нет | test |" in report
    assert "| ru |" in report
    assert "Best configuration" in report


def test_handles_empty_results(tmp_path: Path) -> None:
    report = write_report(tmp_path, tmp_path / "REPORT.md").read_text(encoding="utf-8")

    assert "_No retrieval results yet." in report
