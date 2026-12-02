"""Parse the official WCAG 2.2 JSON into typed success criteria.

The structure is ``principles -> guidelines -> successcriteria``. Obsolete
criteria have an empty ``level`` (for example 4.1.1 Parsing in WCAG 2.2) and
are skipped.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from wcag_assistant.ingest.html_text import html_to_text
from wcag_assistant.schemas import SuccessCriterion

_VERSION_ORDER = {"2.0": 0, "2.1": 1, "2.2": 2}
_WCAG22_TR = "https://www.w3.org/TR/WCAG22/#{slug}"
_UNDERSTANDING = "https://www.w3.org/WAI/WCAG22/Understanding/{slug}.html"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def load_wcag(path: Path | str) -> dict:
    """Load the WCAG JSON snapshot."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def parse_criteria(data: dict) -> list[SuccessCriterion]:
    """Return current (non-obsolete) success criteria in document order."""
    criteria: list[SuccessCriterion] = []

    for principle in data.get("principles", []):
        principle_title = (principle.get("handle") or principle.get("title") or "").strip()
        for guideline in principle.get("guidelines", []):
            guideline_title = (guideline.get("handle") or guideline.get("title") or "").strip()
            for sc in guideline.get("successcriteria", []):
                level = (sc.get("level") or "").strip()
                handle = (sc.get("handle") or "").strip()
                if not level or "obsolete" in handle.lower():
                    continue

                slug = (sc.get("id") or "").strip()
                versions = list(sc.get("versions") or [])
                version_introduced = (
                    min(versions, key=lambda version: _VERSION_ORDER.get(version, 99))
                    if versions
                    else ""
                )

                normative = html_to_text(sc.get("content") or "")
                title = (sc.get("title") or "").strip()
                if title and _norm(title) not in _norm(normative):
                    normative = f"{title}\n\n{normative}".strip()
                if not normative:
                    normative = title

                criteria.append(
                    SuccessCriterion(
                        num=sc["num"],
                        handle=handle,
                        level=level,
                        principle=principle_title,
                        guideline=guideline_title,
                        versions=versions,
                        version_introduced=version_introduced,
                        slug=slug,
                        normative_text=normative,
                        url_tr=_WCAG22_TR.format(slug=slug),
                        url_understanding=_UNDERSTANDING.format(slug=slug),
                    )
                )

    return criteria


def main() -> None:
    """Print a short sanity summary for the downloaded snapshot."""
    raw = Path("data/raw")
    snapshots = sorted(raw.glob("wcag22-*.json"))
    if not snapshots:
        raise SystemExit("no wcag22-*.json snapshot found; run fetch first")
    criteria = parse_criteria(load_wcag(snapshots[-1]))
    levels = {level: sum(sc.level == level for sc in criteria) for level in ("A", "AA", "AAA")}
    print(f"file: {snapshots[-1]}")
    print(f"current criteria: {len(criteria)}")
    print(f"by level: {levels}")


if __name__ == "__main__":
    main()
