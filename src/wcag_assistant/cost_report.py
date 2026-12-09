"""Aggregate JSON logs into latency, refusal, token and cost numbers.

Example:
    make serve 2>&1 | tee /tmp/wcag.log
    uv run python -m wcag_assistant.cost_report --log /tmp/wcag.log

Prices are reference values from settings/env; free models can leave them at 0.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from wcag_assistant.config import Settings, get_settings


def parse_log_line(line: str) -> dict[str, Any] | None:
    """Extract a ``chat_final`` JSON payload from a log line."""
    line = line.strip()
    if not line:
        return None
    start = line.find("{")
    if start == -1:
        return None
    try:
        payload = json.loads(line[start:])
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict) or payload.get("event") != "chat_final":
        return None
    return payload


def _percentile(values: list[float], quantile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(quantile * len(ordered)) - 1))
    return ordered[index]


def summarize(
    events: Iterable[dict[str, Any]],
    *,
    input_price_per_1m: float,
    output_price_per_1m: float,
) -> dict[str, Any]:
    events = list(events)
    n = len(events)
    if n == 0:
        return {
            "answers": 0,
            "refusal_rate": 0.0,
            "p50_latency_ms": 0.0,
            "p95_latency_ms": 0.0,
            "avg_prompt_tokens": 0.0,
            "avg_completion_tokens": 0.0,
            "avg_total_tokens": 0.0,
            "cost_per_1000_usd": 0.0,
            "languages": {},
        }

    latencies = [float(event.get("latency_ms", 0)) for event in events]
    refusals = sum(1 for event in events if event.get("refused"))
    prompt_tokens = [int(event.get("prompt_tokens", 0) or 0) for event in events]
    completion_tokens = [int(event.get("completion_tokens", 0) or 0) for event in events]
    languages: dict[str, int] = {}
    for event in events:
        language = str(event.get("language", "unknown"))
        languages[language] = languages.get(language, 0) + 1

    avg_prompt = sum(prompt_tokens) / n
    avg_completion = sum(completion_tokens) / n
    cost_per_1000 = (
        avg_prompt / 1_000_000 * input_price_per_1m
        + avg_completion / 1_000_000 * output_price_per_1m
    ) * 1000

    return {
        "answers": n,
        "refusal_rate": refusals / n,
        "p50_latency_ms": _percentile(latencies, 0.5),
        "p95_latency_ms": _percentile(latencies, 0.95),
        "avg_prompt_tokens": avg_prompt,
        "avg_completion_tokens": avg_completion,
        "avg_total_tokens": avg_prompt + avg_completion,
        "cost_per_1000_usd": cost_per_1000,
        "languages": languages,
    }


def read_events(lines: Iterable[str]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in lines:
        event = parse_log_line(line)
        if event is not None:
            events.append(event)
    return events


def _prices(settings: Settings, args: argparse.Namespace) -> tuple[float, float]:
    input_price = args.input_price if args.input_price is not None else settings.price_input_per_1m
    output_price = (
        args.output_price if args.output_price is not None else settings.price_output_per_1m
    )
    return input_price, output_price


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggregate chat_final JSON logs")
    parser.add_argument("--log", default="-", help="log file path or - for stdin")
    parser.add_argument("--input-price", type=float, default=None, help="USD per 1M input tokens")
    parser.add_argument("--output-price", type=float, default=None, help="USD per 1M output tokens")
    args = parser.parse_args()

    settings = get_settings()
    input_price, output_price = _prices(settings, args)

    if args.log == "-":
        lines = sys.stdin
    else:
        lines = Path(args.log).read_text(encoding="utf-8").splitlines()

    summary = summarize(
        read_events(lines),
        input_price_per_1m=input_price,
        output_price_per_1m=output_price,
    )
    summary["prices"] = {
        "input_per_1m_usd": input_price,
        "output_per_1m_usd": output_price,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
