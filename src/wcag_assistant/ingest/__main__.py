"""Build the corpus: fetch W3C sources, parse them, chunk, and report stats.

Run with ``python -m wcag_assistant.ingest`` or ``make ingest``.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from wcag_assistant.ingest.chunk import ChunkingConfig, build_chunks, chunk_stats, write_chunks
from wcag_assistant.ingest.fetch import fetch_sources
from wcag_assistant.ingest.parse_understanding import load_understanding
from wcag_assistant.ingest.parse_wcag import load_wcag, parse_criteria


def _snapshot_paths(raw: Path) -> tuple[Path, Path]:
    snapshots = sorted(raw.glob("wcag22-*.json"))
    if not snapshots:
        raise FileNotFoundError(f"no WCAG snapshot under {raw}; run `make ingest` online first")
    manifest = raw / "understanding_manifest.json"
    if not manifest.exists():
        raise FileNotFoundError(f"missing Understanding manifest: {manifest}")
    return snapshots[-1], manifest


def build_corpus(
    *,
    raw_dir: Path | str = Path("data/raw"),
    output: Path | str = Path("data/processed/chunks.jsonl"),
    force: bool = False,
    fetch: bool = True,
) -> tuple[int, int, list[str]]:
    raw = Path(raw_dir)
    if fetch:
        fetched = fetch_sources(raw_dir=raw, force=force)
        wcag_json = fetched.wcag_json
        manifest_path = fetched.manifest
    else:
        wcag_json, manifest_path = _snapshot_paths(raw)

    criteria = parse_criteria(load_wcag(wcag_json))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    understanding: dict[str, list] = {}
    missing_pages: list[str] = []
    for criterion in criteria:
        entry = manifest["understanding"].get(criterion.slug)
        if entry is None:
            missing_pages.append(criterion.num)
            continue
        understanding[criterion.num] = load_understanding(raw / entry["path"])

    chunks = build_chunks(criteria, understanding, ChunkingConfig())
    chunk_ids = {chunk.chunk_id for chunk in chunks}
    if len(chunk_ids) != len(chunks):
        raise RuntimeError("duplicate chunk_id values generated")

    write_chunks(chunks, output)
    stats = chunk_stats(chunks)
    stats["criteria"] = len(criteria)
    stats["understanding_pages"] = len(understanding)
    stats["missing_pages"] = missing_pages
    print(json.dumps(stats, indent=2, ensure_ascii=False))

    if chunks:
        samples = random.sample(chunks, min(3, len(chunks)))
        for chunk in samples:
            preview = chunk.text[:280].replace("\n", " | ")
            print(f"\n[{chunk.chunk_id}] {preview}")

    return len(criteria), len(chunks), missing_pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the WCAG corpus")
    parser.add_argument("--raw-dir", default="data/raw")
    parser.add_argument("--output", default="data/processed/chunks.jsonl")
    parser.add_argument("--force", action="store_true", help="re-download source files")
    parser.add_argument(
        "--no-fetch",
        action="store_true",
        help="rebuild chunks from the committed raw snapshot without network access",
    )
    args = parser.parse_args()

    build_corpus(
        raw_dir=args.raw_dir,
        output=args.output,
        force=args.force,
        fetch=not args.no_fetch,
    )


if __name__ == "__main__":
    main()
