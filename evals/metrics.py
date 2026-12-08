"""Deterministic retrieval and answer metrics."""

from __future__ import annotations

import math
from collections.abc import Collection, Iterable, Sequence


def retrieval_metrics(
    ranked_sc_ids: Sequence[str],
    expected: Collection[str],
    *,
    k: int = 5,
) -> dict[str, float]:
    """hit@k, recall@k and MRR for one question.

    ``ranked_sc_ids`` is the SC id of each retrieved chunk in rank order.
    """
    expected_set = set(expected)
    if not expected_set:
        return {}

    top = list(ranked_sc_ids[:k])
    found = {sc_id for sc_id in top if sc_id in expected_set}
    mrr = 0.0
    for rank, sc_id in enumerate(ranked_sc_ids, start=1):
        if sc_id in expected_set:
            mrr = 1.0 / rank
            break

    return {
        f"hit@{k}": 1.0 if found else 0.0,
        f"recall@{k}": len(found) / len(expected_set),
        "mrr": mrr,
    }


def mean_metrics(rows: Iterable[dict[str, float]]) -> dict[str, float]:
    rows = list(rows)
    if not rows:
        return {}
    keys = rows[0].keys()
    return {key: sum(row[key] for row in rows) / len(rows) for key in keys}


def language_breakdown(
    rows: Iterable[dict],
    *,
    language_key: str = "lang",
    metrics_key: str = "retrieval",
) -> dict[str, dict[str, float]]:
    groups: dict[str, list[dict[str, float]]] = {}
    for row in rows:
        metrics = row.get(metrics_key)
        if not metrics:
            continue
        groups.setdefault(str(row[language_key]), []).append(metrics)
    return {language: mean_metrics(group) for language, group in groups.items()}


def citation_precision_recall(
    cited_sc_ids: Sequence[str],
    expected: Sequence[str],
) -> dict[str, float]:
    cited = set(cited_sc_ids)
    expected_set = set(expected)
    if not cited and not expected_set:
        return {"citation_precision": 1.0, "citation_recall": 1.0}
    if not cited:
        return {"citation_precision": 0.0, "citation_recall": 0.0}
    if not expected_set:
        return {"citation_precision": 0.0, "citation_recall": 1.0}
    overlap = cited & expected_set
    return {
        "citation_precision": len(overlap) / len(cited),
        "citation_recall": len(overlap) / len(expected_set),
    }


def percentile(values: Sequence[float], quantile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(quantile * len(ordered)) - 1))
    return ordered[index]


def refusal_at_threshold(scores: Sequence[float], threshold: float) -> float:
    if not scores:
        return 0.0
    return sum(1 for score in scores if score < threshold) / len(scores)
