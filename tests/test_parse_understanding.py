"""Tests for parsing WCAG Understanding pages."""

from __future__ import annotations

from pathlib import Path

from wcag_assistant.ingest.parse_understanding import parse_understanding

FIXTURES = Path(__file__).parent / "fixtures"


def test_extracts_top_level_sections() -> None:
    html = (FIXTURES / "understanding_sample.html").read_text(encoding="utf-8")
    sections = parse_understanding(html)

    assert [section.section for section in sections] == [
        "brief",
        "intent",
        "benefits",
        "examples",
        "resources",
    ]

    intent = next(section for section in sections if section.section == "intent")
    assert intent.heading == "Intent of Non-text Content"
    assert "nested note about captchas" in intent.text.lower()
    # The direct heading is removed; the chunk prefix carries it instead.
    assert "intent of non-text content" not in intent.text.lower()

    examples = next(section for section in sections if section.section == "examples")
    assert "```" in examples.text
    assert "alt=" in examples.text


def test_missing_sections_are_skipped() -> None:
    sections = parse_understanding(
        "<html><body><section id='intent'><h2>Intent</h2><p>Text.</p></section></body></html>"
    )
    assert [section.section for section in sections] == ["intent"]
