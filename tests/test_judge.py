"""Tests for the LLM-as-judge adapter."""

from __future__ import annotations

from collections.abc import Sequence

from evals.judge import judge_answer

from wcag_assistant.generation.llm import LLMResponse
from wcag_assistant.schemas import Usage


class FakeJudgeLLM:
    def __init__(self, responses: Sequence[str]) -> None:
        self.responses = list(responses)
        self.calls = 0

    async def complete(self, messages, *, temperature=None, max_tokens=None) -> LLMResponse:
        self.calls += 1
        return LLMResponse(
            text=self.responses.pop(0),
            usage=Usage(total_tokens=1),
            model="fake",
        )

    async def stream(self, messages, *, temperature=None, max_tokens=None):
        raise NotImplementedError
        yield


async def test_parses_json_verdict() -> None:
    llm = FakeJudgeLLM(['{"faithful": true, "unsupported_claims": [], "reason": "ok"}'])

    verdict = await judge_answer("question", "sources", "answer", llm)

    assert verdict.faithful is True
    assert verdict.reason == "ok"


async def test_retries_malformed_json_once() -> None:
    llm = FakeJudgeLLM(
        [
            "not json",
            'Here: {"faithful": false, "unsupported_claims": ["x"], "reason": "bad"}',
        ]
    )

    verdict = await judge_answer("question", "sources", "answer", llm)

    assert verdict.faithful is False
    assert verdict.unsupported_claims == ["x"]
    assert llm.calls == 2


async def test_unparseable_output_fails_safe() -> None:
    llm = FakeJudgeLLM(["nope", "still nope"])

    verdict = await judge_answer("question", "sources", "answer", llm)

    assert verdict.faithful is False
    assert "parse" in verdict.reason
