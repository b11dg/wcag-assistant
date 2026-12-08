"""Tests for deterministic eval metrics."""

from __future__ import annotations

from evals.metrics import (
    citation_precision_recall,
    percentile,
    refusal_at_threshold,
    retrieval_metrics,
)


def test_hit_recall_and_mrr() -> None:
    metrics = retrieval_metrics(["2.5.8", "1.1.1", "1.4.3"], {"1.1.1", "1.4.3"})

    assert metrics["hit@5"] == 1.0
    assert metrics["recall@5"] == 1.0
    assert metrics["mrr"] == 0.5


def test_miss_and_partial_recall() -> None:
    metrics = retrieval_metrics(["2.5.8", "1.1.1"], {"1.1.1", "1.2.4"}, k=2)

    assert metrics["hit@2"] == 1.0
    assert metrics["recall@2"] == 0.5
    assert metrics["mrr"] == 0.5


def test_hit_at_k_ignores_lower_ranks() -> None:
    metrics = retrieval_metrics(["2.5.8", "1.1.1"], {"1.1.1"}, k=1)

    assert metrics["hit@1"] == 0.0
    assert metrics["recall@1"] == 0.0


def test_empty_expected_returns_no_metrics() -> None:
    assert retrieval_metrics(["1.1.1"], set()) == {}


def test_citation_precision_and_recall() -> None:
    metrics = citation_precision_recall(["1.1.1", "2.5.8"], ["1.1.1", "1.4.3"])

    assert metrics["citation_precision"] == 0.5
    assert metrics["citation_recall"] == 0.5


def test_refusal_at_threshold() -> None:
    assert refusal_at_threshold([0.1, 0.5, 0.9], 0.5) == 1 / 3
    assert refusal_at_threshold([], 0.5) == 0.0


def test_percentile() -> None:
    assert percentile([1, 2, 3, 4], 0.5) == 2
    assert percentile([], 0.95) == 0.0
