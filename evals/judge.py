"""LLM-as-judge faithfulness check.

The judge sees the question, the numbered source context and the answer, and
returns JSON. Output is parsed with pydantic and retried once on malformed JSON.
Use a different model from the generator when possible.
"""

from __future__ import annotations

from pydantic import BaseModel, ValidationError

from wcag_assistant.generation.llm import ChatModel

JUDGE_SYSTEM_PROMPT = """\
You are a strict faithfulness judge for a WCAG assistant. You receive a question,
the numbered source chunks that were available, and an answer.

Decide whether every factual claim in the answer is supported by the sources.
Numbering markers do not need to be perfect; judge the claims.

Return JSON only, with this shape:
{"faithful": true, "unsupported_claims": [], "reason": "short explanation"}

If any claim is not supported, set faithful to false and list the unsupported
claims briefly. Do not add commentary outside the JSON object.
"""


class JudgeVerdict(BaseModel):
    faithful: bool
    unsupported_claims: list[str] = []
    reason: str = ""


def _parse_verdict(text: str) -> JudgeVerdict:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON object in judge output")
    return JudgeVerdict.model_validate_json(text[start : end + 1])


async def judge_answer(
    question: str,
    context: str,
    answer: str,
    llm: ChatModel,
) -> JudgeVerdict:
    messages = [
        {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Question:\n{question}\n\nSources:\n{context}\n\nAnswer:\n{answer}",
        },
    ]

    for _ in range(2):
        response = await llm.complete(messages, temperature=0.0, max_tokens=300)
        try:
            return _parse_verdict(response.text)
        except (ValueError, ValidationError):
            continue

    return JudgeVerdict(
        faithful=False,
        unsupported_claims=[],
        reason="judge output could not be parsed",
    )
