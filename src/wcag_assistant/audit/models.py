"""Models for the HTML audit API."""

from __future__ import annotations

from pydantic import BaseModel, Field

from wcag_assistant.schemas import Locale, Source


class AxeNode(BaseModel):
    target: str
    html: str = ""
    failure_summary: str = ""


class AxeViolation(BaseModel):
    rule_id: str
    impact: str = "minor"
    help: str = ""
    description: str = ""
    sc_ids: list[str] = Field(default_factory=list)
    nodes: list[AxeNode] = Field(default_factory=list)


class AuditViolationResult(BaseModel):
    rule_id: str
    impact: str
    help: str
    description: str
    sc_ids: list[str]
    nodes: list[AxeNode]
    explanation: str = ""
    fix: str = ""
    sources: list[Source] = Field(default_factory=list)
    refused: bool = False
    error: str | None = None


class AuditReport(BaseModel):
    violations: list[AuditViolationResult]
    language: Locale
    latency_ms: int = 0
