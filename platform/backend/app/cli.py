"""Standalone operator CLI for RooflineOS (`roofline-cli`).

Supports CI/CD deployment gates, multi-accelerator Pareto comparisons,
turnkey ZIP bundle exports, live in-process roofline-router verification,
and SQLite audit ledger inspection.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from app.config import BACKEND_ROOT
from app.db import init_db, ledger_stats, log_simulation_run, query_runs
from app.services.mission_compiler import (
    MISSION_PRESETS,
    build_mission_bundle_zip,
    compare_hardware_for_mission,
    compile_mission,
)


def _resolve_payload(args: argparse.Namespace) -> dict[str, Any]:
    if getattr(args, "preset", None):
        if args.preset not in MISSION_PRESETS:
            raise SystemExit(f"Unknown preset '{args.preset}'. Choose from: {', '.join(MISSION_PRESETS)}")
        p = dict(MISSION_PRESETS[args.preset])
        p.pop("preset_id", None)
        return p
    return {
        "name": args.name,
        "modality": args.modality,
        "model_params_b": args.model_b,
        "hardware_id": args.hardware,
        "num_devices": args.devices,
        "slo_ttft_ms": args.slo_ttft_ms,
        "slo_tpot_ms": args.slo_tpot_ms,
        "outlier_magnitude_x": args.outlier_x,
        "target_bits": args.bits,
        "context_tokens": args.context,
    }


def _add_mission_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--preset", choices=list(MISSION_PRESETS.keys()), help="Use a flagship mission preset")
    p.add_argument("--name", default="CLI Custom Mission")
    p.add_argument("--modality", default="llm", choices=["llm", "posttrain_peft", "visual_diffusion", "edge_mcu"])
    p.add_argument("--model-b", type=float, default=70.0)
    p.add_argument("--hardware", default="h100_sxm_80gb")
    p.add_argument("--devices", type=int, default=8)
    p.add_argument("--slo-ttft-ms", type=float, default=500.0)
    p.add_argument("--slo-tpot-ms", type=float, default=35.0)
    p.add_argument("--outlier-x", type=float, default=50.0)
    p.add_argument("--bits", type=int, default=4)
    p.add_argument("--context", type=int, default=131072)
    p.add_argument("--json", action="store_true", dest="as_json", help="Emit machine-readable JSON")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="roofline-cli", description="RooflineOS Unified Mission Compiler & Verification CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pre = sub.add_parser("presets", help="List built-in flagship mission presets")
    p_pre.add_argument("--json", action="store_true", dest="as_json")

    p_comp = sub.add_parser("compile", help="Compile a mission into cross-layer stages & deployment artifacts")
    _add_mission_args(p_comp)

    p_cmp = sub.add_parser("compare", help="Compare all compatible accelerators for a mission")
    _add_mission_args(p_cmp)

    p_exp = sub.add_parser("export-bundle", help="Export a turnkey deployment .zip bundle")
    _add_mission_args(p_exp)
    p_exp.add_argument("--out", required=True, help="Output .zip file path")

    p_ver = sub.add_parser("verify-live", help="Verify compiled hysteresis policy on live in-process roofline-router")
    _add_mission_args(p_ver)

    p_led = sub.add_parser("ledger", help="Inspect recent SQLite audit ledger runs")
    p_led.add_argument("--limit", type=int, default=10)
    p_led.add_argument("--module", default=None)
    p_led.add_argument("--json", action="store_true", dest="as_json")

    p_load = sub.add_parser("loadtest", help="Run a bounded OpenAI-compatible diurnal load test")
    p_load.add_argument("--target", required=True, help="Router or OpenAI-compatible API base URL")
    p_load.add_argument("--concurrency-curve", choices=["diurnal"], default="diurnal")
    p_load.add_argument("--requests-per-level", type=int, default=2)
    p_load.add_argument("--max-concurrency", type=int, default=8)
    p_load.add_argument("--slo-ttft-ms", type=float, default=500.0)
    p_load.add_argument("--slo-tpot-ms", type=float, default=40.0)
    p_load.add_argument("--model", default="default")
    p_load.add_argument("--json", action="store_true", dest="as_json")

    p_pf = sub.add_parser("preflight", help="Run executable Production Acceptance Preflight Gate for a workload family")
    p_pf.add_argument("--family", default="serving", choices=["serving", "precision", "edge", "visual", "training"])
    p_pf.add_argument("--target", default="", help="Named external target URL (serving)")
    p_pf.add_argument("--workload-ref", default="", help="Pinned trace, calibration corpus, clip set, or dataset split ref/hash")
    p_pf.add_argument("--artifact-ref", default="", help="Pinned full-precision source checkpoint ref/hash")
    p_pf.add_argument("--device-ref", default="", help="Named accelerator, edge board, or cluster topology")
    p_pf.add_argument("--rubric-ref", default="", help="Pinned blind perceptual review rubric ref (visual)")
    p_pf.add_argument("--operator", default="", help="Operator principal ID")
    p_pf.add_argument("--reviewer", default="", help="Independent human reviewer principal ID")
    p_pf.add_argument("--rollback-ref", default="", help="Auditable rollback / kill-criterion runbook ref")
    p_pf.add_argument("--json", action="store_true", dest="as_json")

    p_acc = sub.add_parser("accept", help="Run symmetric 5-family acceptance runner (preflight-gated)")
    p_acc.add_argument("--family", required=True, choices=["serving", "precision", "edge", "visual", "training"])
    p_acc.add_argument("--out-dir", required=True, help="Output directory for SHA-256 acceptance bundle")
    p_acc.add_argument("--target", default="")
    p_acc.add_argument("--workload-ref", default="")
    p_acc.add_argument("--artifact-ref", default="")
    p_acc.add_argument("--device-ref", default="")
    p_acc.add_argument("--rubric-ref", default="")
    p_acc.add_argument("--operator", default="")
    p_acc.add_argument("--reviewer", default="")
    p_acc.add_argument("--rollback-ref", default="")
    p_acc.add_argument("--dry-run-local-rehearsal", action="store_true")
    p_acc.add_argument("--json", action="store_true", dest="as_json")

    return parser


def main(argv: list[str] | None = None) -> int:
    init_db()
    args = build_parser().parse_args(argv)

    if args.command == "presets":
        presets = list(MISSION_PRESETS.values())
        if args.as_json:
            print(json.dumps({"presets": presets}, indent=2))
        else:
            for p in presets:
                print(f"{p['preset_id']:32s} | {p['modality']:16s} | {p['hardware_id']:18s} | {p['name']}")
        return 0

    if args.command == "compile":
        payload = _resolve_payload(args)
        res = compile_mission(**payload)
        log_simulation_run(
            module="mission_compiler",
            hardware_id=payload["hardware_id"],
            request_obj=payload,
            summary_obj={"verdict": res["verdict"], "stages": len(res["stages"]), "kill_criterion": res["kill_criterion"]},
            passed_kill=res["verdict"] == "SIMULATED_FEASIBLE",
        )
        if args.as_json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Mission: {res['mission_name']} [simulated feasibility: {res['verdict']}]")
            print("Deployment authorization: not granted")
            print(f"Hardware: {res['hardware_name']} | Decode B=1 Util: {res['roofline_b1_util_pct']}% | Hysteresis: {res['hysteresis']['b_on']}/{res['hysteresis']['b_off']}")
            print(f"Kill Criterion: {res['kill_criterion']}")
            for st in res["stages"]:
                print(f"  - {st['stage']}: {st['decision']} ({st['metric']})")
        return 0 if res["verdict"] == "SIMULATED_FEASIBLE" else 1

    if args.command == "compare":
        payload = _resolve_payload(args)
        payload.pop("hardware_id", None)
        res = compare_hardware_for_mission(**payload)
        if args.as_json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Recommended: {res['recommended_hardware_id']}")
            for c in res["candidates"]:
                print(f"  {c['hardware_id']:20s} | {c['verdict']:16s} | ${c['hourly_fleet_usd']:6.2f}/hr | B=1 {c['roofline_b1_util_pct']:5.2f}%")
        return 0

    if args.command == "export-bundle":
        payload = _resolve_payload(args)
        compiled = compile_mission(**payload)
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(build_mission_bundle_zip(compiled))
        if args.as_json:
            print(json.dumps({"out": str(out_path), "bytes": out_path.stat().st_size, "verdict": compiled["verdict"]}))
        else:
            print(f"Wrote {out_path} ({out_path.stat().st_size} bytes, verdict={compiled['verdict']})")
        return 0

    if args.command == "verify-live":
        payload = _resolve_payload(args)
        compiled = compile_mission(**payload)
        hyst = compiled["hysteresis"]
        router_pkg = BACKEND_ROOT.parent / "router"
        if str(router_pkg) not in sys.path:
            sys.path.insert(0, str(router_pkg))
        from roofline_router.benchmark import run_benchmark

        report = asyncio.run(run_benchmark(low_threshold=int(hyst["b_on"]), high_threshold=int(hyst["b_off"]), prefix_chars=512))
        verified = (
            report.total_requests >= 50
            and report.speculation_toggles >= 1
            and report.speculation_on_requests > 0
            and report.speculation_off_requests > 0
            and report.prefix_hit_rate > 0.5
        )
        out = {
            "telemetry_mode": "live_router_in_process_proxy",
            "claims_allowed": False,
            "verified": verified,
            "compiled_hysteresis": hyst,
            "total_requests": report.total_requests,
            "p95_ms": round(report.p95_latency_ms, 2),
            "prefix_hit_rate_pct": round(report.prefix_hit_rate * 100.0, 1),
            "speculation_toggles": report.speculation_toggles,
        }
        log_simulation_run(
            module="mission_live_verify",
            hardware_id=payload["hardware_id"],
            request_obj=payload,
            summary_obj=out,
            passed_kill=verified,
        )
        if args.as_json:
            print(json.dumps(out, indent=2))
        else:
            status = "VERIFIED_PASS" if verified else "VERIFY_FAILED"
            print(f"{status} | hyst={hyst['b_on']}/{hyst['b_off']} | reqs={out['total_requests']} | p95={out['p95_ms']}ms | prefix={out['prefix_hit_rate_pct']}% | toggles={out['speculation_toggles']}")
        return 0 if verified else 1

    if args.command == "loadtest":
        from app.services.loadtest import run_loadtest

        receipt = asyncio.run(run_loadtest(
            args.target, requests_per_level=args.requests_per_level,
            max_concurrency=args.max_concurrency, slo_ttft_ms=args.slo_ttft_ms,
            slo_tpot_ms=args.slo_tpot_ms, model=args.model,
            api_key=os.environ.get("OPENAI_API_KEY"),
        ))
        summary = {key: value for key, value in receipt.items() if key != "observations"}
        receipt["run_id"] = log_simulation_run(
            module="router_http_loadtest", hardware_id=receipt["target"],
            request_obj={key: receipt[key] for key in ("target", "model", "trace_id", "trace_sha256", "concurrency_curve", "max_concurrency", "slo")},
            summary_obj=summary, passed_kill=receipt["error_count"] == 0 and receipt["completed_count"] == receipt["request_count"],
        )
        print(json.dumps(receipt if args.as_json else {k: v for k, v in receipt.items() if k != "observations"}, indent=2))
        return 0 if receipt["error_count"] == 0 else 1

    if args.command == "preflight":
        from app.services.production_preflight import evaluate_production_preflight

        receipt = evaluate_production_preflight(
            family=args.family,
            target_ref=args.target,
            workload_ref=args.workload_ref,
            artifact_ref=args.artifact_ref,
            device_ref=args.device_ref,
            rubric_ref=args.rubric_ref,
            operator_principal=args.operator,
            reviewer_principal=args.reviewer,
            rollback_ref=args.rollback_ref,
        )
        receipt["run_id"] = log_simulation_run(
            module="production_preflight",
            hardware_id=args.device_ref.strip() or f"preflight:{args.family}",
            request_obj={"family": args.family, "target_ref": args.target, "device_ref": args.device_ref},
            summary_obj={
                "family": receipt["family"],
                "overall_status": receipt["overall_status"],
                "passed_count": receipt["passed_count"],
                "failed_count": receipt["failed_count"],
                "receipt_sha256": receipt["receipt_sha256"],
            },
            passed_kill=receipt["overall_status"] == "READY_FOR_EXTERNAL_ACCEPTANCE_RUN",
        )
        if args.as_json:
            print(json.dumps(receipt, indent=2))
        else:
            print(f"[{receipt['overall_status']}] family={receipt['family']} ({receipt['passed_count']}/{receipt['total_checks']} passed) sha256={receipt['receipt_sha256'][:16]}...")
            for chk in receipt["checks"]:
                print(f"  - [{chk['status']:7s}] {chk['title']}: {chk['detail']}")
        return 0 if receipt["overall_status"] == "READY_FOR_EXTERNAL_ACCEPTANCE_RUN" else 2

    if args.command == "accept":
        exp_dir = BACKEND_ROOT.parent / "experiments"
        if str(exp_dir) not in sys.path:
            sys.path.insert(0, str(exp_dir))
        from family_acceptance_runner import run_family_acceptance

        try:
            receipt = run_family_acceptance(
                family=args.family,
                out_dir=Path(args.out_dir),
                dry_run_local_rehearsal=args.dry_run_local_rehearsal,
                target_ref=args.target,
                workload_ref=args.workload_ref,
                artifact_ref=args.artifact_ref,
                device_ref=args.device_ref,
                rubric_ref=args.rubric_ref,
                operator_principal=args.operator,
                reviewer_principal=args.reviewer,
                rollback_ref=args.rollback_ref,
            )
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if args.as_json:
            print(json.dumps(receipt, indent=2))
        else:
            print(f"[{receipt['decision']}] family={receipt['family']} mode={receipt['telemetry_mode']} manifest={receipt['manifest_sha256'][:16]}...")
        return 0

    if args.command == "ledger":
        runs = query_runs(limit=args.limit, module=args.module)
        stats = ledger_stats()
        if args.as_json:
            print(json.dumps({"stats": stats, "runs": runs}, indent=2))
        else:
            print(f"Ledger: {stats['total_runs']} runs ({stats['pass_rate_pct']}% pass)")
            for r in runs:
                flag = "PASS" if r["passed_kill_criteria"] else "FAIL"
                print(f"  #{r['id']:4d} | {flag} | {r['module']:20s} | {r['hardware_id']:18s} | {r['created_at']}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
