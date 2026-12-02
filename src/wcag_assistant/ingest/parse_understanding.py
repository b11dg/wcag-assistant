"""Extract the top-level sections from a WCAG Understanding page.

Understanding pages are generated HTML with top-level ``<section id="...">``
blocks such as ``brief``, ``intent``, ``benefits``, ``examples`` and
``resources``. Nested sections belong to their parent and are rendered as part
of it.
"""

from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup, Tag

from wcag_assistant.ingest.html_text import html_to_text
from wcag_assistant.schemas import UnderstandingSection

_HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")


def _direct_heading(section: Tag) -> Tag | None:
    for child in section.children:
        if isinstance(child, Tag) and child.name in _HEADINGS:
            return child
    return None


def parse_understanding(html: str) -> list[UnderstandingSection]:
    """Parse top-level sections from Understanding HTML."""
    soup = BeautifulSoup(html, "lxml")
    sections = [s for s in soup.find_all("section") if s.find_parent("section") is None]

    result: list[UnderstandingSection] = []
    for section in sections:
        section_id = (section.get("id") or "").strip()
        if not section_id:
            continue

        heading_tag = _direct_heading(section)
        heading = heading_tag.get_text(" ", strip=True) if heading_tag is not None else section_id
        if heading_tag is not None:
            # The heading is stored separately and repeated in the chunk prefix.
            heading_tag.decompose()

        text = html_to_text(str(section))
        if not text:
            continue
        result.append(UnderstandingSection(section=section_id, heading=heading, text=text))

    if not result:
        main = soup.find("main") or soup.body
        if main is not None:
            text = html_to_text(str(main))
            if text:
                result.append(UnderstandingSection(section="content", heading="", text=text))

    return result


def load_understanding(path: Path | str) -> list[UnderstandingSection]:
    """Load and parse one Understanding HTML file."""
    return parse_understanding(Path(path).read_text(encoding="utf-8"))
