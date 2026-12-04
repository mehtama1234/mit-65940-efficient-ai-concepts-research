"""Run the pinned eight-case probe through RooflineOS's bounded evaluator."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from app.services.task_evaluator import execute_task_suite


HERE = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-ref", required=True, help="Unique immutable run reference")
    parser.add_argument("--target", default="http://127.0.0.1:8080")
    parser.add_argument("--target-id", default="local-loopback-qwen-cpu")
    parser.add_argument("--model-id", default="Qwen2.5-0.5B-Instruct-Q4_0")
    parser.add_argument("--evaluator-revision", required=True)
    parser.add_argument("--output", type=Path, default=HERE / "task-report.json")
    args = parser.parse_args()

    suite = json.loads((HERE / "task-suite.json").read_text())
    canonical = json.dumps(suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    report = asyncio.run(execute_task_suite(
        suite=suite,
        expected_ref=suite["suite_id"],
        expected_sha256=hashlib.sha256(canonical).hexdigest(),
        expected_case_count=len(suite["cases"]),
        target_url=args.target,
        target_id=args.target_id,
        model_id=args.model_id,
        evaluator_revision=args.evaluator_revision,
        run_ref=args.run_ref,
    ))
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "suite_sha256": report["suite_sha256"],
        "transcript_sha256": report["transcript_sha256"],
        "score": report["score"],
        "wall_time_seconds": report["wall_time_seconds"],
        "target_identity_verified": report["target_identity_verified"],
        "claims_allowed": report["claims_allowed"],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
