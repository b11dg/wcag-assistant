"""Golden-set schema and loader."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from wcag_assistant.schemas import Locale

QuestionType = Literal["direct", "conceptual", "implementation", "out_of_scope", "adversarial"]
Split = Literal["dev", "test"]


class GoldenQuestion(BaseModel):
    id: str
    question: str
    lang: Locale
    type: QuestionType
    expected_sc: list[str] = Field(default_factory=list)
    notes: str = ""
    split: Split = "dev"
    reviewed: bool = False


def load_golden(path: Path | str = Path("evals/golden.jsonl")) -> list[GoldenQuestion]:
    questions: list[GoldenQuestion] = []
    seen: set[str] = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        question = GoldenQuestion.model_validate_json(line)
        if question.id in seen:
            raise ValueError(f"duplicate golden id: {question.id}")
        seen.add(question.id)
        questions.append(question)
    return questions
