"""Run axe-core on a static HTML snippet in an offline headless Chromium.

Security model for v1:
- user scripts are removed before rendering and the browser context blocks all
  network requests, so paste-in HTML cannot call external services;
- the browser runs with a hard timeout and returns only the first few violations
  and nodes to keep response size and latency bounded.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

from bs4 import BeautifulSoup

from wcag_assistant.audit.models import AxeNode, AxeViolation

AXE_SCRIPT = Path(__file__).with_name("axe.min.js")

AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]

_IMPACT_ORDER = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
_SC_TAG = re.compile(r"^wcag([1-4])([1-5])(\d+)$")
_REMOVE_TAGS = ("script", "iframe", "object", "embed", "base", "meta", "link")


def sanitize_html(html: str) -> str:
    """Strip executable markup; wrap plain fragments into a complete document.

    A full document (one that mentions doctype/html/head/body) is left without
    an injected ``lang`` or ``<title>`` so axe can report missing ones.
    """
    full_document = bool(re.search(r"<\s*(?:!doctype|html|head|body)\b", html, re.I))
    soup = BeautifulSoup(html, "lxml")

    for tag in soup(_REMOVE_TAGS):
        tag.decompose()
    for element in soup.find_all(True):
        for attr in list(element.attrs):
            name = str(attr).lower()
            value = element.attrs.get(attr)
            text = " ".join(value) if isinstance(value, list) else str(value or "")
            unsafe_url = name in {
                "href",
                "src",
                "action",
                "formaction",
                "xlink:href",
            } and text.strip().lower().startswith(("javascript:", "data:text/html"))
            if name.startswith("on") or name == "srcdoc" or unsafe_url:
                del element.attrs[attr]

    if not full_document:
        if soup.html is None:  # pragma: no cover - lxml always creates html for fragments
            soup = BeautifulSoup(
                f'<html lang="en"><head><title>Audit</title></head><body>{html}</body></html>',
                "lxml",
            )
        if not soup.html.get("lang"):
            soup.html["lang"] = "en"
        if soup.head is None:
            soup.html.insert(0, soup.new_tag("head"))
        if soup.title is None:
            title = soup.new_tag("title")
            title.string = "WCAG audit"
            soup.head.append(title)
    return str(soup)


def custom_violations(document: str, *, max_nodes: int = 5) -> list[AxeViolation]:
    """Static checks for patterns axe-core does not report as WCAG failures."""
    soup = BeautifulSoup(document, "lxml")
    violations: list[AxeViolation] = []

    bare_anchors = [anchor for anchor in soup.find_all("a") if not anchor.get("href")]
    if bare_anchors:
        nodes = [
            AxeNode(
                target="a:not([href])",
                html=str(anchor)[:500],
                failure_summary="Anchor has no href and is not keyboard-focusable.",
            )
            for anchor in bare_anchors[:max_nodes]
        ]
        violations.append(
            AxeViolation(
                rule_id="anchor-without-href",
                impact="moderate",
                help="Anchor elements should have an href",
                description=(
                    "An <a> without href has no link role and cannot receive keyboard focus. "
                    "Use <a href> for navigation, <button> for actions, or remove the element."
                ),
                sc_ids=["4.1.2"],
                nodes=nodes,
            )
        )
    return violations


def sc_ids_from_tags(tags: list[str]) -> list[str]:
    """Map axe rule tags such as ``wcag143`` and ``wcag2411`` to ``1.4.3``."""
    found: list[str] = []
    for tag in tags:
        match = _SC_TAG.match(tag)
        if match:
            sc_id = ".".join(match.groups())
            if sc_id not in found:
                found.append(sc_id)
    return found


async def run_axe(
    html: str,
    *,
    timeout_seconds: float = 20.0,
    max_violations: int = 5,
    max_nodes: int = 5,
) -> list[AxeViolation]:
    """Render ``html`` offline and return WCAG violation groups from axe-core."""
    document = sanitize_html(html)

    async def _run() -> list[AxeViolation]:
        from playwright.async_api import async_playwright

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            try:
                context = await browser.new_context(
                    viewport={"width": 1280, "height": 900},
                    java_script_enabled=True,
                )
                await context.route("**/*", lambda route: route.abort())
                page = await context.new_page()
                await page.set_content(document, wait_until="domcontentloaded")
                await page.add_script_tag(path=str(AXE_SCRIPT))
                raw = await page.evaluate(
                    """async (tags) => {
                        const results = await axe.run(document, {
                            runOnly: { type: 'tag', values: tags },
                            resultTypes: ['violations'],
                        });
                        return results.violations.map((violation) => ({
                            id: violation.id,
                            impact: violation.impact || 'minor',
                            help: violation.help || '',
                            description: violation.description || '',
                            tags: violation.tags || [],
                            nodes: (violation.nodes || []).map((node) => ({
                                target: Array.isArray(node.target)
                                    ? node.target.join(' ')
                                    : String(node.target || ''),
                                html: node.html || '',
                                failureSummary: node.failureSummary || '',
                            })),
                        }));
                    }""",
                    AXE_TAGS,
                )
            finally:
                await browser.close()

        violations: list[AxeViolation] = []
        for item in raw:
            sc_ids = sc_ids_from_tags(list(item.get("tags", [])))
            if not sc_ids:
                continue
            nodes = [
                AxeNode(
                    target=str(node.get("target", "")),
                    html=str(node.get("html", ""))[:500],
                    failure_summary=str(node.get("failureSummary", "")),
                )
                for node in list(item.get("nodes", []))[:max_nodes]
            ]
            violations.append(
                AxeViolation(
                    rule_id=str(item.get("id", "")),
                    impact=str(item.get("impact", "minor")),
                    help=str(item.get("help", "")),
                    description=str(item.get("description", "")),
                    sc_ids=sc_ids,
                    nodes=nodes,
                )
            )
        violations.extend(custom_violations(document, max_nodes=max_nodes))
        violations.sort(key=lambda item: (_IMPACT_ORDER.get(item.impact, 9), item.rule_id))
        return violations[:max_violations]

    return await asyncio.wait_for(_run(), timeout=timeout_seconds)
