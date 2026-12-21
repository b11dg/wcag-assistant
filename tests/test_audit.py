"""Tests for the static HTML audit flow."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import httpx

from wcag_assistant.api.main import create_app
from wcag_assistant.audit.axe import run_axe, sanitize_html, sc_ids_from_tags
from wcag_assistant.audit.graph import build_audit_graph, run_audit
from wcag_assistant.audit.models import AxeNode, AxeViolation
from wcag_assistant.config import Settings
from wcag_assistant.generation.llm import LLMResponse
from wcag_assistant.schemas import Chunk, Usage


def test_sanitize_html_removes_executable_markup_and_wraps_fragment() -> None:
    cleaned = sanitize_html(
        '<script>alert(1)</script><img src="x" onerror="alert(2)">'
        '<a href="javascript:alert(3)">x</a>'
    )
    lowered = cleaned.lower()
    assert "<script" not in lowered
    assert "onerror" not in lowered
    assert "javascript:" not in lowered
    assert "<title>" in lowered
    assert 'lang="en"' in lowered


def test_sanitize_html_keeps_full_document_without_lang_and_title() -> None:
    cleaned = sanitize_html("<html><body><a>Placeholder</a></body></html>")
    assert "lang=" not in cleaned
    assert "<title" not in cleaned.lower()


def test_sc_ids_from_tags_maps_axe_wcag_tags() -> None:
    assert sc_ids_from_tags(["wcag2a", "wcag2aa", "wcag111", "wcag143"]) == ["1.1.1", "1.4.3"]
    assert sc_ids_from_tags(["wcag2411", "wcag412", "best-practice"]) == ["2.4.11", "4.1.2"]


async def test_run_axe_finds_missing_alt_in_offline_browser() -> None:
    violations = await run_axe('<img src="photo.png">', timeout_seconds=30)
    image_alt = [item for item in violations if item.rule_id == "image-alt"]
    assert image_alt
    assert "1.1.1" in image_alt[0].sc_ids
    assert image_alt[0].nodes[0].target


async def test_run_axe_flags_missing_lang_title_and_bare_anchor() -> None:
    violations = await run_axe("<html><body><a>Placeholder</a></body></html>", timeout_seconds=30)
    rules = {item.rule_id: item for item in violations}
    assert "html-has-lang" in rules
    assert rules["html-has-lang"].sc_ids == ["3.1.1"]
    assert "document-title" in rules
    assert rules["document-title"].sc_ids == ["2.4.2"]
    assert "anchor-without-href" in rules
    assert rules["anchor-without-href"].sc_ids == ["4.1.2"]


def _chunk() -> Chunk:
    return Chunk(
        chunk_id="1.1.1#normative#0",
        parent_id="1.1.1",
        sc_id="1.1.1",
        sc_title="Non-text Content",
        level="A",
        principle="Perceivable",
        guideline="Text Alternatives",
        section="Normative",
        type="normative",
        url_tr="https://www.w3.org/TR/WCAG22/#non-text-content",
        url_understanding="https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html",
        text="All non-text content has a text alternative.",
    )


@dataclass
class FakePipeline:
    sc_chunks: dict[str, list[Chunk]] = field(default_factory=dict)

    def chunks_for_sc(self, sc_id: str) -> list[Chunk]:
        return list(self.sc_chunks.get(sc_id, []))


@dataclass
class FakeLLM:
    texts: list[str]

    def __post_init__(self) -> None:
        self.calls = 0

    async def complete(self, messages: Sequence[dict[str, str]], **_: object) -> LLMResponse:
        self.calls += 1
        text = self.texts.pop(0) if self.texts else ""
        return LLMResponse(text=text, usage=Usage(total_tokens=1), model="fake")


def _settings(**overrides) -> Settings:
    values = {
        "llm_model": "fake",
        "llm_api_key": "secret",
        "rate_limit_per_minute": 100,
        "max_body_bytes": 16384,
        "cors_origins": "http://allowed.test",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


async def _fake_axe(*_: object, **__: object) -> list[AxeViolation]:
    return [
        AxeViolation(
            rule_id="image-alt",
            impact="critical",
            help="Images must have alternate text",
            description="Ensure img elements have alternate text",
            sc_ids=["1.1.1"],
            nodes=[AxeNode(target="img", html='<img src="x">')],
        )
    ]


async def test_graph_explains_violation_with_cited_sources() -> None:
    settings = _settings()
    graph = build_audit_graph(
        retriever=FakePipeline({"1.1.1": [_chunk()]}),
        llm=FakeLLM(
            [
                '{"explanation": "Images need a text alternative [1].", '
                '"fix": "Add a descriptive alt attribute [1]."}'
            ]
        ),
        settings=settings,
        axe_runner=_fake_axe,
    )

    report = await run_audit(graph, '<p>Contact us</p><img src="x">')

    assert report.language.value == "en"
    assert len(report.violations) == 1
    violation = report.violations[0]
    assert violation.rule_id == "image-alt"
    assert violation.refused is False
    assert "text alternative" in violation.explanation
    assert "alt attribute" in violation.fix
    assert len(violation.sources) == 1
    assert violation.sources[0].sc_id == "1.1.1"


async def test_graph_refuses_invalid_citations_and_drops_sources() -> None:
    graph = build_audit_graph(
        retriever=FakePipeline({"1.1.1": [_chunk()]}),
        llm=FakeLLM(['{"explanation": "No cite", "fix": "No cite"}'] * 2),
        settings=_settings(),
        axe_runner=_fake_axe,
    )

    report = await run_audit(graph, '<p>Contact us</p><img src="x">')

    violation = report.violations[0]
    assert violation.refused is True
    assert violation.sources == []
    assert violation.fix == ""


async def test_audit_api_returns_violations() -> None:
    pipeline = FakePipeline({"1.1.1": [_chunk()]})
    llm = FakeLLM(['{"explanation": "Use alt [1].", "fix": "Add alt [1]."}'])
    app = create_app(settings=_settings(), pipeline=pipeline, llm=llm, axe_runner=_fake_axe)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/audit", json={"html": '<img src="x">'})

    assert response.status_code == 200
    body = response.json()
    assert body["violations"][0]["rule_id"] == "image-alt"
    assert body["violations"][0]["sources"][0]["sc_id"] == "1.1.1"


async def test_audit_api_rejects_empty_html() -> None:
    app = create_app(
        settings=_settings(),
        pipeline=FakePipeline(),
        llm=FakeLLM([]),
        axe_runner=_fake_axe,
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/audit", json={"html": "   "})

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_html"
