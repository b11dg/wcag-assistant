"""Fetch the WCAG 2.2 JSON and Understanding pages from W3C sources.

Sources are stored as dated snapshots under ``data/raw``. The script is
idempotent: existing non-empty files are reused unless ``--force`` is passed.
A manifest and ``SOURCES.md`` record the exact repository commit and URLs.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import dataclass, field
from datetime import date as date_cls
from pathlib import Path

import httpx

from wcag_assistant.ingest.parse_wcag import load_wcag, parse_criteria

WCAG_JSON_URL = "https://www.w3.org/WAI/WCAG22/wcag.json"
W3C_REPO = "w3c/wcag"
UNDERSTANDING_VERSIONS = ("20", "21", "22")
RAW_BASE = "https://raw.githubusercontent.com/{repo}/{ref}/{path}"
API_BASE = "https://api.github.com"
USER_AGENT = "wcag-assistant/0.1 (+https://github.com/b11dg/wcag-assistant)"


@dataclass
class FetchResult:
    wcag_json: Path
    manifest: Path
    sources: Path
    ref: str
    criteria_count: int
    understanding_count: int
    missing: list[str] = field(default_factory=list)


def _client() -> httpx.Client:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(timeout=60, follow_redirects=True, headers=headers)


def _get_json(client: httpx.Client, url: str) -> dict | list:
    for attempt in range(3):
        response = client.get(url)
        if response.status_code == 200:
            return response.json()
        if response.status_code in (403, 429) and attempt < 2:
            time.sleep(2 * (attempt + 1))
            continue
        response.raise_for_status()
    raise RuntimeError(f"could not fetch {url}")


def _download(client: httpx.Client, url: str, destination: Path, force: bool) -> bool:
    if not force and destination.exists() and destination.stat().st_size > 0:
        return False
    for attempt in range(3):
        response = client.get(url)
        if response.status_code == 200:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(response.content)
            return True
        if response.status_code in (403, 429, 500, 502, 503, 504) and attempt < 2:
            time.sleep(2 * (attempt + 1))
            continue
        response.raise_for_status()
    raise RuntimeError(f"could not download {url}")


def _resolve_ref(client: httpx.Client, override: str | None) -> str:
    if override:
        return override
    repo = _get_json(client, f"{API_BASE}/repos/{W3C_REPO}")
    branch = repo.get("default_branch", "main") if isinstance(repo, dict) else "main"
    commit = _get_json(client, f"{API_BASE}/repos/{W3C_REPO}/commits/{branch}")
    if not isinstance(commit, dict) or "sha" not in commit:
        raise RuntimeError("could not resolve W3C repository commit")
    return str(commit["sha"])


def _list_understanding(client: httpx.Client, ref: str) -> dict[str, dict]:
    mapping: dict[str, dict] = {}
    for version in UNDERSTANDING_VERSIONS:
        url = f"{API_BASE}/repos/{W3C_REPO}/contents/understanding/{version}?ref={ref}"
        items = _get_json(client, url)
        if not isinstance(items, list):
            continue
        for item in items:
            name = str(item.get("name", ""))
            if item.get("type") != "file" or not name.endswith(".html"):
                continue
            slug = name[: -len(".html")]
            path = f"understanding/{version}/{name}"
            mapping[slug] = {
                "version": version,
                "name": name,
                "path": path,
                "url": str(
                    item.get("download_url") or RAW_BASE.format(repo=W3C_REPO, ref=ref, path=path)
                ),
            }
    return mapping


def _write_sources(
    path: Path,
    *,
    fetch_date: str,
    wcag_json: Path,
    ref: str,
    criteria_count: int,
    mapping: dict[str, dict],
    downloaded: int,
    missing: list[str],
) -> None:
    version_counts = {
        version: sum(entry["version"] == version for entry in mapping.values())
        for version in UNDERSTANDING_VERSIONS
    }
    lines = [
        "# W3C sources",
        "",
        f"- Snapshot date: {fetch_date}",
        f"- WCAG 2.2 JSON: {WCAG_JSON_URL}",
        f"- Local JSON: `{wcag_json.as_posix()}`",
        f"- W3C repository: <https://github.com/{W3C_REPO}>",
        f"- Pinned commit: `{ref}`",
        f"- Understanding files by directory: {version_counts}",
        f"- Current success criteria: {criteria_count}",
        f"- Understanding pages downloaded: {downloaded}",
        f"- Missing Understanding pages: {missing or 'none'}",
        "",
        "The files are unmodified snapshots of W3C material. Attribution and the",
        "W3C Document License are described in `NOTICE.md`.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def fetch_sources(
    raw_dir: Path | str = Path("data/raw"),
    *,
    fetch_date: str | None = None,
    ref: str | None = None,
    force: bool = False,
) -> FetchResult:
    """Download the WCAG JSON and all Understanding pages for current criteria."""
    raw = Path(raw_dir)
    raw.mkdir(parents=True, exist_ok=True)
    fetch_date = fetch_date or date_cls.today().isoformat()

    with _client() as client:
        pinned_ref = _resolve_ref(client, ref)

        wcag_json = raw / f"wcag22-{fetch_date}.json"
        _download(client, WCAG_JSON_URL, wcag_json, force)

        criteria = parse_criteria(load_wcag(wcag_json))
        mapping = _list_understanding(client, pinned_ref)

        manifest_entries: dict[str, dict] = {}
        downloaded = 0
        missing: list[str] = []
        for criterion in criteria:
            entry = mapping.get(criterion.slug)
            if entry is None:
                missing.append(criterion.num)
                continue
            destination = raw / entry["path"]
            if _download(client, entry["url"], destination, force):
                downloaded += 1
            manifest_entries[criterion.slug] = {
                "sc_id": criterion.num,
                "version": entry["version"],
                "path": entry["path"],
                "url": entry["url"],
            }

    manifest_path = raw / "understanding_manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "generated": fetch_date,
                "repo": W3C_REPO,
                "ref": pinned_ref,
                "understanding": manifest_entries,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    sources_path = raw / "SOURCES.md"
    _write_sources(
        sources_path,
        fetch_date=fetch_date,
        wcag_json=wcag_json,
        ref=pinned_ref,
        criteria_count=len(criteria),
        mapping=mapping,
        downloaded=len(manifest_entries),
        missing=missing,
    )

    return FetchResult(
        wcag_json=wcag_json,
        manifest=manifest_path,
        sources=sources_path,
        ref=pinned_ref,
        criteria_count=len(criteria),
        understanding_count=len(manifest_entries),
        missing=missing,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch W3C WCAG 2.2 sources")
    parser.add_argument("--raw-dir", default="data/raw", help="output directory")
    parser.add_argument("--date", help="snapshot date (YYYY-MM-DD), defaults to today")
    parser.add_argument("--ref", help="W3C repository commit or branch to pin")
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    args = parser.parse_args()

    result = fetch_sources(
        raw_dir=args.raw_dir,
        fetch_date=args.date,
        ref=args.ref,
        force=args.force,
    )
    print(f"wcag json: {result.wcag_json}")
    print(f"pinned ref: {result.ref}")
    print(f"criteria: {result.criteria_count}")
    print(f"understanding pages: {result.understanding_count}")
    if result.missing:
        print(f"missing: {result.missing}")


if __name__ == "__main__":
    main()
