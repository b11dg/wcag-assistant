"""Sample citation URLs from the corpus and check that they resolve.

This is a maintenance script, not part of CI:

    uv run python scripts/check_links.py --limit 20
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="Check sampled WCAG URLs")
    parser.add_argument("--chunks", default="data/processed/chunks.jsonl")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()

    chunks = [
        json.loads(line)
        for line in Path(args.chunks).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    urls = sorted(
        {chunk["url_tr"] for chunk in chunks} | {chunk["url_understanding"] for chunk in chunks}
    )
    sample = random.sample(urls, min(args.limit, len(urls)))

    failures = 0
    headers = {"User-Agent": "wcag-assistant-link-check/0.1"}
    with httpx.Client(timeout=args.timeout, follow_redirects=True, headers=headers) as client:
        for url in sample:
            try:
                response = client.get(url)
                ok = response.status_code == 200
                status = response.status_code
            except httpx.HTTPError:
                ok = False
                status = "error"
            print(f"{'OK  ' if ok else 'FAIL'} {status} {url}")
            failures += 0 if ok else 1

    if failures:
        raise SystemExit(f"{failures} link(s) failed")


if __name__ == "__main__":
    main()
