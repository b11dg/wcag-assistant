"""Tests for parsing the official WCAG 2.2 JSON."""

from __future__ import annotations

from pathlib import Path

import pytest

from wcag_assistant.ingest.parse_wcag import load_wcag, parse_criteria

FIXTURES = Path(__file__).parent / "fixtures"
REAL_SNAPSHOT = Path(__file__).resolve().parents[1] / "data/raw/wcag22-2026-12-02.json"


def test_parses_current_criteria_and_skips_obsolete() -> None:
    criteria = parse_criteria(load_wcag(FIXTURES / "wcag_sample.json"))

    assert [criterion.num for criterion in criteria] == ["1.1.1", "3.2.1"]

    criterion = criteria[0]
    assert criterion.handle == "Non-text Content"
    assert criterion.level == "A"
    assert criterion.principle == "Perceivable"
    assert criterion.guideline == "Text Alternatives"
    assert criterion.versions == ["2.0", "2.1", "2.2"]
    assert criterion.version_introduced == "2.0"
    assert criterion.url_tr.endswith("#non-text-content")
    assert criterion.url_understanding.endswith("/non-text-content.html")
    assert "text alternative" in criterion.normative_text


@pytest.mark.skipif(not REAL_SNAPSHOT.exists(), reason="real WCAG snapshot not available")
def test_real_snapshot_has_86_current_criteria() -> None:
    criteria = parse_criteria(load_wcag(REAL_SNAPSHOT))

    assert len(criteria) == 86
    assert "4.1.1" not in {criterion.num for criterion in criteria}
    assert {criterion.level for criterion in criteria} <= {"A", "AA", "AAA"}
