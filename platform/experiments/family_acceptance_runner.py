#!/usr/bin/env python3
"""Symmetric 5-Family Acceptance Runner (`serving`, `precision`, `edge`, `visual`, `training`).

Every family runs `evaluate_production_preflight(family=...)` first and fails closed
unless `--dry-run-local-rehearsal` is explicitly passed (honestly labeled as rehearsal,
never production acceptance, with `claims_allowed: False` and `decision: "hold"`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "platform" / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.physics.cluster import plan_cluster  # noqa: E402
from app.physics.compression import evaluate_quant_recipes  # noqa: E402
from app.physics.edge import solve_edge_deployment  # noqa: E402
from app.physics.visual import plan_visual_generation  # noqa: E402
from app.services.production_preflight import SUPPORTED_FAMILIES, evaluate_production_preflight  # noqa: E402
from app.services.regime_controller import run_serving_simulation  # noqa: E402


def _family_arms(family: str) -> tuple[dict[str, Any], dict[str, Any]]:
    if family == "serving":
        sim = run_serving_simulation(hardware_id="h100_sxm_80gb", num_gpus=8, model_params_b=70.0)
        return (
            {"arm": "static_colocated_fp8", "kv_waste_pct": sim["summary"]["kv_waste_contiguous_pct"], "goodput_gain_pct": 0.0},
            {"arm": "regime_aware_hysteresis_paged", "kv_waste_pct": sim["summary"]["kv_waste_paged_pct"], "goodput_gain_pct": sim["summary"]["goodput_gain_vs_coloc_pct"]},
        )
    if family == "precision":
        q = evaluate_quant_recipes(model_family="llm_70b", outlier_magnitude_x=50.0)
        baseline = q["recipes"][0]
        winner = q["winner"]
        return (
            {
                "arm": baseline["method"],
                "synthetic_output_mse": baseline["synthetic_output_mse"],
                "estimated_weight_memory_gb": baseline["estimated_weight_memory_gb"],
            },
            {
                "arm": winner["method"],
                "synthetic_output_mse": winner["synthetic_output_mse"],
                "synthetic_mse_reduction_x": winner["synthetic_mse_reduction_x"],
                "estimated_weight_memory_gb": winner["estimated_weight_memory_gb"],
            },
        )
    if family == "edge":
        full = solve_edge_deployment(sram_budget_kb=256.0, enable_patch_inference=False, enable_tinyengine_inplace=False)
        opt = solve_edge_deployment(sram_budget_kb=256.0, enable_patch_inference=True, enable_tinyengine_inplace=True)
        return (
            {"arm": "full_frame_unoptimized", "peak_sram_kb": full["optimized_peak_sram_kb"], "fits_sram": full["fits_sram"]},
            {"arm": f"mcunetv2_{opt['patch_grid']}", "peak_sram_kb": opt["optimized_peak_sram_kb"], "fits_sram": opt["fits_sram"], "reduction_x": opt["peak_sram_reduction_x"]},
        )
    if family == "visual":
        base = plan_visual_generation(resolution=2048, dcae_factor=8, attention_mode="softmax", enable_svdquant_w4a4=False, target_vram_gb=32.0)
        opt = plan_visual_generation(resolution=2048, dcae_factor=32, attention_mode="sana_linear", generation_paradigm="var_hart", enable_svdquant_w4a4=True, target_vram_gb=32.0)
        return (
            {"arm": "vae8x_softmax_fp16", "tokens_per_frame": base["tokens_per_frame"], "vram_gb": base["optimized_vram_gb"], "fits_vram": base["fits_target_vram"]},
            {"arm": "dcae32x_sana_var_w4a4", "tokens_per_frame": opt["tokens_per_frame"], "vram_gb": opt["optimized_vram_gb"], "fits_vram": opt["fits_target_vram"], "speedup_x": opt["total_speedup_x"]},
        )
    if family == "training":
        c = plan_cluster(mode="posttrain", model_params_b=32.0, num_gpus=1, gpu_hbm_gb=48.0)
        return (
            {"arm": "full_finetune_fp16", "memory_gb": c["full_finetune_gb"], "fits_48gb": c["full_finetune_gb"] <= 48.0},
            {"arm": "qlora_4bit_nf4", "memory_gb": c["qlora_4bit_gb"], "fits_48gb": c["fits_single_gpu_qlora"], "reduction_x": c["qlora_reduction_x"]},
        )
    raise ValueError(f"Unsupported family: {family}")


def run_family_acceptance(
    *,
    family: str,
    out_dir: Path,
    dry_run_local_rehearsal: bool = False,
    target_ref: str = "",
    workload_ref: str = "",
    artifact_ref: str = "",
    device_ref: str = "",
    rubric_ref: str = "",
    operator_principal: str = "",
    reviewer_principal: str = "",
    rollback_ref: str = "",
) -> dict[str, Any]:
    if family not in SUPPORTED_FAMILIES:
        raise ValueError(f"Unsupported family '{family}'. Choose from: {', '.join(SUPPORTED_FAMILIES)}")

    preflight = evaluate_production_preflight(
        family=family,
        target_ref=target_ref,
        workload_ref=workload_ref,
        artifact_ref=artifact_ref,
        device_ref=device_ref,
        rubric_ref=rubric_ref,
        operator_principal=operator_principal,
        reviewer_principal=reviewer_principal,
        rollback_ref=rollback_ref,
    )
    if not dry_run_local_rehearsal and preflight["overall_status"] != "READY_FOR_EXTERNAL_ACCEPTANCE_RUN":
        raise RuntimeError(
            f"Production preflight blocked for '{family}' ({preflight['passed_count']}/{preflight['total_checks']} passed). "
            "Pass --dry-run-local-rehearsal only for non-production rehearsal."
        )

    arm_a, arm_b = _family_arms(family)
    receipt = {
        "telemetry_mode": "local_rehearsal_physics_kernel" if dry_run_local_rehearsal else f"external_{family}_acceptance_run",
        "claims_allowed": False,
        "execution_authorized": False,
        "recorded_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "family": family,
        "contract_profile": SUPPORTED_FAMILIES[family]["contract_profile"],
        "preflight_status": preflight["overall_status"],
        "preflight_receipt_sha256": preflight["receipt_sha256"],
        "arm_a_baseline": arm_a,
        "arm_b_candidate": arm_b,
        "decision": "hold" if dry_run_local_rehearsal else "ready_for_human_meaning_review",
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "preflight-receipt.json": preflight,
        "arm-a-baseline.json": arm_a,
        "arm-b-candidate.json": arm_b,
        "comparison-receipt.json": receipt,
    }
    hashes: dict[str, str] = {}
    for fname, obj in files.items():
        raw = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        (out_dir / fname).write_text(raw, encoding="utf-8")
        hashes[fname] = hashlib.sha256(raw.encode("utf-8")).hexdigest()

    manifest = {
        "family": family,
        "telemetry_mode": receipt["telemetry_mode"],
        "claims_allowed": False,
        "bundle_files": hashes,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    receipt["manifest_sha256"] = hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Symmetric 5-Family Acceptance Runner")
    parser.add_argument("--family", required=True, choices=list(SUPPORTED_FAMILIES.keys()))
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--target", default="")
    parser.add_argument("--workload-ref", default="")
    parser.add_argument("--artifact-ref", default="")
    parser.add_argument("--device-ref", default="")
    parser.add_argument("--rubric-ref", default="")
    parser.add_argument("--operator", default="")
    parser.add_argument("--reviewer", default="")
    parser.add_argument("--rollback-ref", default="")
    parser.add_argument("--dry-run-local-rehearsal", action="store_true")
    args = parser.parse_args()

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
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
