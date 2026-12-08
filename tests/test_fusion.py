"""Tests for Reciprocal Rank Fusion."""

from __future__ import annotations

import pytest

from wcag_assistant.retrieval.fusion import rrf


def test_single_ranking_preserves_order() -> None:
    fused = rrf([["a", "b", "c"]])

    assert [document_id for document_id, _ in fused] == ["a", "b", "c"]


def test_documents_in_only_one_ranking_are_kept() -> None:
    fused = dict(rrf([["a", "b"], ["b", "c"]]))

    assert set(fused) == {"a", "b", "c"}
    assert fused["b"] == pytest.approx(1 / 61 + 1 / 62)
    assert fused["a"] == pytest.approx(1 / 61)
    assert fused["c"] == pytest.approx(1 / 62)


def test_rrf_scores_follow_the_formula() -> None:
    fused = dict(rrf([["a", "b"]], k=10))

    assert fused["a"] == pytest.approx(1 / 11)
    assert fused["b"] == pytest.approx(1 / 12)


def test_ties_are_broken_deterministically_by_id() -> None:
    fused = rrf([["b", "a"], ["a", "b"]])

    assert [document_id for document_id, _ in fused] == ["a", "b"]


def test_invalid_k_is_rejected() -> None:
    with pytest.raises(ValueError):
        rrf([["a"]], k=0)
