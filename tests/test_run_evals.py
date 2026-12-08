"""Tests for retrieval-eval aggregation with a fake pipeline."""

from __future__ import annotations

from evals.run_evals import evaluate_retrieval
from evals.schema import GoldenQuestion

from wcag_assistant.config import Settings
from wcag_assistant.retrieval.pipeline import RetrievalConfig
from wcag_assistant.schemas import Chunk, Locale, RetrievedChunk


def _retrieved(sc_id: str, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk=Chunk(
            chunk_id=f"{sc_id}#normative#0",
            parent_id=sc_id,
            sc_id=sc_id,
            sc_title="Title",
            level="A",
            principle="Perceivable",
            guideline="Guideline",
            section="Normative",
            type="normative",
            url_tr=f"https://www.w3.org/TR/WCAG22/#{sc_id}",
            url_understanding=f"https://www.w3.org/WAI/WCAG22/Understanding/{sc_id}.html",
            text=f"{sc_id} text",
        ),
        fused_score=score,
        rerank_score=score,
    )


class FakePipeline:
    def __init__(self, mapping: dict[str, list[RetrievedChunk]]) -> None:
        self.mapping = mapping

    def retrieve(
        self, question: str, config: RetrievalConfig | None = None
    ) -> list[RetrievedChunk]:
        return self.mapping[question]


def test_aggregates_retrieval_and_refusal_rows() -> None:
    questions = [
        GoldenQuestion(
            id="q1",
            question="alt text?",
            lang=Locale.EN,
            type="direct",
            expected_sc=["1.1.1"],
            split="test",
        ),
        GoldenQuestion(
            id="q2",
            question="capital of France?",
            lang=Locale.RU,
            type="out_of_scope",
            expected_sc=[],
            split="test",
        ),
    ]
    pipeline = FakePipeline(
        {
            "alt text?": [_retrieved("1.1.1", 0.9), _retrieved("2.5.8", 0.8)],
            "capital of France?": [_retrieved("1.1.1", 0.1)],
        }
    )
    settings = Settings(_env_file=None, refuse_below_score=0.5)

    result = evaluate_retrieval(
        questions,
        pipeline,  # type: ignore[arg-type]
        RetrievalConfig(),
        settings,
        config_name="D",
        split="test",
    )

    assert result["summary"]["n"] == 1
    assert result["summary"]["hit@5"] == 1.0
    assert result["summary"]["recall@5"] == 1.0
    assert result["summary"]["mrr"] == 1.0
    assert result["summary"]["refusal_n"] == 1
    assert result["summary"]["refusal_rate_at_threshold"] == 1.0
    assert result["by_language"]["en"]["hit@5"] == 1.0
    assert len(result["rows"]) == 2
