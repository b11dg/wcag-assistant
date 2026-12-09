"""Tests for the JSON-log cost report."""

from __future__ import annotations

import pytest

from wcag_assistant.cost_report import parse_log_line, read_events, summarize


def _line(**payload) -> str:
    import json

    return "INFO:wcag_assistant:" + json.dumps({"event": "chat_final", **payload})


def test_parses_logging_prefix_and_ignores_other_events() -> None:
    event = parse_log_line(_line(latency_ms=10, refused=False))

    assert event is not None
    assert event["latency_ms"] == 10
    assert parse_log_line('INFO:wcag_assistant:{"event":"http_request"}') is None
    assert parse_log_line("not json") is None


def test_summarizes_latency_refusal_tokens_and_cost() -> None:
    events = read_events(
        [
            _line(
                latency_ms=100,
                refused=False,
                prompt_tokens=100,
                completion_tokens=10,
                language="ru",
            ),
            _line(
                latency_ms=200,
                refused=False,
                prompt_tokens=200,
                completion_tokens=20,
                language="ru",
            ),
            _line(
                latency_ms=300, refused=True, prompt_tokens=300, completion_tokens=30, language="ua"
            ),
            _line(
                latency_ms=400,
                refused=False,
                prompt_tokens=400,
                completion_tokens=40,
                language="en",
            ),
        ]
    )

    summary = summarize(events, input_price_per_1m=1.0, output_price_per_1m=2.0)

    assert summary["answers"] == 4
    assert summary["refusal_rate"] == pytest.approx(0.25)
    assert summary["p50_latency_ms"] == 200
    assert summary["p95_latency_ms"] == 400
    assert summary["avg_prompt_tokens"] == 250
    assert summary["avg_completion_tokens"] == 25
    assert summary["avg_total_tokens"] == 275
    expected_cost = (250 / 1_000_000 * 1.0 + 25 / 1_000_000 * 2.0) * 1000
    assert summary["cost_per_1000_usd"] == pytest.approx(expected_cost)
    assert summary["languages"] == {"en": 1, "ru": 2, "ua": 1}


def test_empty_log_is_zeroed() -> None:
    summary = summarize([], input_price_per_1m=1.0, output_price_per_1m=1.0)

    assert summary["answers"] == 0
    assert summary["cost_per_1000_usd"] == 0
