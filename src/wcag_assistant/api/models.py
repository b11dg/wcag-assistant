"""Pydantic models for the HTTP API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(description="User question; the answer follows its language.")


class AuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    html: str = Field(description="Static HTML fragment to audit.")


class ErrorBody(BaseModel):
    code: str
    message: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    index_loaded: bool
    corpus_snapshot: str
    embed_model: str
    rerank_model: str
    llm_model: str
    llm_configured: bool


class SuccessCriterionResponse(BaseModel):
    sc_id: str
    title: str
    level: str
    principle: str
    guideline: str
    url_tr: str
    url_understanding: str
