"""Deterministic CI gate for retrieval quality.

Runs config D on the golden test split and compares hit@5 with the committed
baseline. A drop larger than ``--tolerance`` fails the run.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from evals.run_evals import CONFIGS, build_pipeline, evaluate_retrieval
from evals.schema import load_golden
from wcag_assistant.config import get_settings

BASELINE_PATH = Path("evals/baseline.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail if retrieval hit@5 regressed")
    parser.add_argument("--baseline", default=str(BASELINE_PATH))
    parser.add_argument("--tolerance", type=float, default=0.08)
    args = parser.parse_args()

    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    split = str(baseline.get("split", "test"))
    config_name = str(baseline.get("config", "D"))
    baseline_hit = float(baseline["hit@5"])

    settings = get_settings()
    questions = [q for q in load_golden() if q.split == split]
    pipeline = build_pipeline(config_name, settings)
    result = evaluate_retrieval(
        questions,
        pipeline,
        CONFIGS[config_name],
        settings,
        config_name=config_name,
        split=split,
    )

    current_hit = float(result["summary"].get("hit@5", 0.0))
    delta = current_hit - baseline_hit
    print(
        json.dumps(
            {
                "config": config_name,
                "split": split,
                "baseline_hit@5": baseline_hit,
                "current_hit@5": current_hit,
                "delta": round(delta, 4),
                "tolerance": args.tolerance,
            },
            indent=2,
        )
    )

    if current_hit < baseline_hit - args.tolerance:
        print("FAIL: retrieval hit@5 regressed beyond tolerance", file=sys.stderr)
        raise SystemExit(1)
    print("OK: retrieval hit@5 within tolerance")


if __name__ == "__main__":
    main()
