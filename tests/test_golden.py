"""Sanity checks for the committed golden set."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from evals.schema import load_golden

from wcag_assistant.ingest.parse_wcag import load_wcag, parse_criteria

REPO = Path(__file__).resolve().parents[1]


def _known_sc_ids() -> set[str]:
    snapshot = sorted((REPO / "data/raw").glob("wcag22-*.json"))[-1]
    return {criterion.num for criterion in parse_criteria(load_wcag(snapshot))}


def test_golden_set_shape() -> None:
    questions = load_golden(REPO / "evals/golden.jsonl")

    assert len(questions) >= 40
    assert len({question.id for question in questions}) == len(questions)
    types = Counter(question.type for question in questions)
    assert types["direct"] >= 10
    assert types["conceptual"] >= 8
    assert types["implementation"] >= 6
    assert types["out_of_scope"] >= 5
    assert types["adversarial"] >= 5
    assert {question.split for question in questions} == {"dev", "test"}


def test_languages_are_distributed() -> None:
    questions = load_golden(REPO / "evals/golden.jsonl")
    counts = Counter(question.lang.value for question in questions)

    assert counts["ru"] >= 12
    assert counts["ua"] >= 12
    assert counts["en"] >= 6


def test_expected_sc_ids_exist_in_the_snapshot() -> None:
    known = _known_sc_ids()
    questions = load_golden(REPO / "evals/golden.jsonl")

    for question in questions:
        assert set(question.expected_sc) <= known, question.id
        if question.type in {"out_of_scope", "adversarial"}:
            assert question.expected_sc == [], question.id
        else:
            assert question.expected_sc, question.id
