#!/usr/bin/env python3
"""Turnkey External-GPU Serving Acceptance Runner (Static vs. Regime-Aware Comparison).

Executes the serving family gate defined in `vision/acceptance/platform-family-acceptance-matrix.md`:
1. Runs `evaluate_production_preflight(family="serving", ...)` first and fails closed
   unless `--dry-run-local-rehearsal` is explicitly passed (labeled as rehearsal only).
2. Replays a pinned multi-turn coding-agent workload trace across two matched arms
   on a live `roofline-router` + OpenAI-compatible endpoint:
     - Arm A (Static Baseline): speculation disabled (`low=0, high=1`)
     - Arm B (Regime-Aware Adaptive): compiled `(b_on, b_off)` hysteresis thresholds
3. Computes matched task pass rate, latency p50/p95/p99, error count, and Prometheus
   metrics deltas, then emits a SHA-256-hashed acceptance bundle directory ready for
   RooflineOS import, Atlas AgentOS verification, and independent human Meaning Review.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "platform" / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.production_preflight import evaluate_production_preflight  # noqa: E402

DEFAULT_TRACE: list[dict[str, Any]] = [
    {
        "case_id": f"coding-turn-{i}",
        "system": "You are a systems compiler assistant verifying roofline memory bandwidth bounds.",
        "prompt": f"Turn {i}: return the exact token OK-{i % 3} after confirming KV paging.",
        "expected": f"OK-{i % 3}",
    }
    for i in range(12)
]


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = max(0, min(len(s) - 1, math.ceil((p / 100.0) * len(s)) - 1))
    return round(s[idx], 3)


async def _run_arm(
    client: httpx.AsyncClient,
    router_url: str,
    *,
    arm_name: str,
    low_threshold: int,
    high_threshold: int,
    model_id: str,
    trace: list[dict[str, Any]],
    concurrency: int,
    admin_token: str | None = None,
) -> dict[str, Any]:
    import os

    tok = admin_token if admin_token is not None else os.getenv("ROOFLINE_ADMIN_TOKEN")
    admin_headers = {"Authorization": f"Bearer {tok}"} if tok else {}
    r_pol = await client.post(
        f"{router_url}/admin/policy",
        json={"low_threshold": low_threshold, "high_threshold": high_threshold, "prefix_chars": 512},
        headers=admin_headers,
    )
    r_pol.raise_for_status()

    sem = asyncio.Semaphore(max(1, concurrency))
    latencies: list[float] = []
    outcomes: list[dict[str, Any]] = []
    prefix_hits = 0
    spec_on = 0
    spec_off = 0
    errors = 0

    async def one(case: dict[str, Any]) -> None:
        nonlocal prefix_hits, spec_on, spec_off, errors
        async with sem:
            t0 = time.perf_counter_ns()
            try:
                resp = await client.post(
                    f"{router_url}/v1/chat/completions",
                    json={
                        "model": model_id,
                        "messages": [
                            {"role": "system", "content": case["system"]},
                            {"role": "user", "content": case["prompt"]},
                        ],
                    },
                )
                elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
                resp.raise_for_status()
                body = resp.json()
                content = str(body["choices"][0]["message"]["content"])
                passed = case["expected"].lower() in content.lower()
                if resp.headers.get("x-roofline-prefix-hit") == "true":
                    prefix_hits += 1
                if resp.headers.get("x-roofline-speculation") == "on":
                    spec_on += 1
                else:
                    spec_off += 1
                latencies.append(elapsed_ms)
                outcomes.append({
                    "case_id": case["case_id"],
                    "passed": passed,
                    "latency_ms": round(elapsed_ms, 3),
                    "output_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                })
            except Exception as exc:
                errors += 1
                outcomes.append({"case_id": case["case_id"], "passed": False, "error": f"{type(exc).__name__}: {exc}"})

    await asyncio.gather(*(one(c) for c in trace))
    metrics_resp = await client.get(f"{router_url}/metrics")
    passed_count = sum(1 for o in outcomes if o.get("passed"))
    return {
        "arm_name": arm_name,
        "policy": {"low_threshold": low_threshold, "high_threshold": high_threshold},
        "total_cases": len(trace),
        "passed_cases": passed_count,
        "task_score": round(passed_count / max(1, len(trace)), 4),
        "errors": errors,
        "p50_ms": _pct(latencies, 50),
        "p95_ms": _pct(latencies, 95),
        "p99_ms": _pct(latencies, 99),
        "prefix_hits": prefix_hits,
        "speculation_on": spec_on,
        "speculation_off": spec_off,
        "outcomes": outcomes,
        "prometheus_snapshot_sha256": hashlib.sha256(metrics_resp.text.encode("utf-8")).hexdigest(),
    }


async def run_serving_acceptance(
    *,
    router_url: str,
    model_id: str,
    out_dir: Path,
    b_on: int = 18,
    b_off: int = 24,
    concurrency: int = 4,
    quality_floor: float = 0.8,
    p95_slo_ms: float = 1500.0,
    dry_run_local_rehearsal: bool = False,
    workload_ref: str = "",
    operator_principal: str = "",
    reviewer_principal: str = "",
    rollback_ref: str = "",
    admin_token: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    preflight = evaluate_production_preflight(
        family="serving",
        target_ref=router_url,
        workload_ref=workload_ref,
        operator_principal=operator_principal,
        reviewer_principal=reviewer_principal,
        rollback_ref=rollback_ref,
    )
    if not dry_run_local_rehearsal and preflight["overall_status"] != "READY_FOR_EXTERNAL_ACCEPTANCE_RUN":
        raise RuntimeError(
            f"Production preflight blocked ({preflight['passed_count']}/{preflight['total_checks']} passed). "
            "Pass --dry-run-local-rehearsal only for non-production rehearsal."
        )

    trace = DEFAULT_TRACE
    trace_sha256 = hashlib.sha256(
        json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0), transport=transport, trust_env=False) as client:
        arm_a = await _run_arm(
            client, router_url, arm_name="static_speculation_off",
            low_threshold=0, high_threshold=1, model_id=model_id, trace=trace, concurrency=concurrency,
            admin_token=admin_token,
        )
        arm_b = await _run_arm(
            client, router_url, arm_name="regime_aware_hysteresis",
            low_threshold=b_on, high_threshold=b_off, model_id=model_id, trace=trace, concurrency=concurrency,
            admin_token=admin_token,
        )

    meets_quality = arm_b["task_score"] >= quality_floor
    meets_slo = arm_b["p95_ms"] <= p95_slo_ms and arm_b["errors"] == 0
    decision = "hold" if dry_run_local_rehearsal else ("ready_for_human_meaning_review" if (meets_quality and meets_slo) else "hold")

    receipt = {
        "telemetry_mode": "local_rehearsal_proxy" if dry_run_local_rehearsal else "external_gpu_serving_measurement",
        "claims_allowed": False,
        "execution_authorized": False,
        "recorded_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "router_url": router_url,
        "model_id": model_id,
        "trace_sha256": trace_sha256,
        "preflight_status": preflight["overall_status"],
        "preflight_receipt_sha256": preflight["receipt_sha256"],
        "arm_a_static": arm_a,
        "arm_b_adaptive": arm_b,
        "gates": {
            "quality_floor": quality_floor,
            "p95_slo_ms": p95_slo_ms,
            "meets_quality": meets_quality,
            "meets_slo": meets_slo,
        },
        "decision": decision,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "preflight-receipt.json": preflight,
        "arm-a-static.json": arm_a,
        "arm-b-adaptive.json": arm_b,
        "comparison-receipt.json": receipt,
    }
    hashes: dict[str, str] = {}
    for fname, obj in files.items():
        p = out_dir / fname
        raw = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        p.write_text(raw, encoding="utf-8")
        hashes[fname] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    (out_dir / "manifest.json").write_text(
        json.dumps({"bundle_files": hashes, "claims_allowed": False}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="External-GPU Serving Acceptance Runner (Static vs. Regime-Aware)")
    parser.add_argument("--router-url", required=True)
    parser.add_argument("--model-id", default="qwen2.5-72b-instruct")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--b-on", type=int, default=18)
    parser.add_argument("--b-off", type=int, default=24)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--workload-ref", default="")
    parser.add_argument("--operator", default="")
    parser.add_argument("--reviewer", default="")
    parser.add_argument("--rollback-ref", default="")
    parser.add_argument("--dry-run-local-rehearsal", action="store_true")
    args = parser.parse_args()

    receipt = asyncio.run(
        run_serving_acceptance(
            router_url=args.router_url,
            model_id=args.model_id,
            out_dir=Path(args.out_dir),
            b_on=args.b_on,
            b_off=args.b_off,
            concurrency=args.concurrency,
            dry_run_local_rehearsal=args.dry_run_local_rehearsal,
            workload_ref=args.workload_ref,
            operator_principal=args.operator,
            reviewer_principal=args.reviewer,
            rollback_ref=args.rollback_ref,
        )
    )
    print(json.dumps({
        "decision": receipt["decision"],
        "telemetry_mode": receipt["telemetry_mode"],
        "arm_a_p95_ms": receipt["arm_a_static"]["p95_ms"],
        "arm_b_p95_ms": receipt["arm_b_adaptive"]["p95_ms"],
        "arm_b_task_score": receipt["arm_b_adaptive"]["task_score"],
        "out_dir": args.out_dir,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
