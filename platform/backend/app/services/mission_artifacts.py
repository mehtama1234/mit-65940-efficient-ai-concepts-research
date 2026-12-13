"""Pure artifact, candidate-recipe, report, and verification-receipt builders for the Mission Compiler router."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException

from app.config import HARDWARE_CATALOG
from app.physics.cluster import plan_cluster
from app.physics.edge import solve_edge_deployment
from app.physics.visual import plan_visual_generation
from app.services.identity import Principal
from app.services.mission_helpers import (
    build_latency_summary,
    build_producer_metadata,
    canonical_sha256,
    required_slo,
    required_task_quality_floor,
)
from app.services.platform_contracts import contract_validation_error

_SHA256_RE = re.compile(r"[a-f0-9]{64}")


def build_precision_candidates(
    profile: dict[str, Any],
    workload: dict[str, Any],
    recipes: dict[str, Any],
    hardware_name: str,
    memory_budget_gb: float,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Build simulated precision recipe candidates and planner verdicts."""
    candidates: list[dict[str, Any]] = []
    simulated_verdicts: dict[str, str] = {}
    for recipe in recipes["recipes"]:
        candidate_id = "candidate-precision-" + hashlib.sha256(recipe["method"].encode()).hexdigest()[:16]
        weight_fit = recipe["estimated_weight_memory_gb"] <= memory_budget_gb
        verdict = "SIMULATED_WEIGHT_FIT" if weight_fit else "SIMULATED_WEIGHT_OVER_BUDGET"
        simulated_verdicts[candidate_id] = verdict
        candidates.append({
            "candidate_id": candidate_id,
            "components": [{
                "kind": "simulated_precision_recipe",
                "hardware_id": profile["hardware_id"],
                "hardware_name": hardware_name,
                "recipe_method": recipe["method"],
                "kernel_config": recipe["kernel_config"],
                "source_checkpoint_sha256": profile["source_checkpoint_sha256"],
                "calibration_data_sha256": profile["calibration_data_sha256"],
                "task_evaluation_ref": workload["task_evaluation_ref"],
                "compiler_id": profile["compiler_id"],
                "compiler_version": profile["compiler_version"],
                "simulated_feasible": weight_fit,
                "simulated_planner_verdict": verdict,
                "task_quality_status": "unknown",
                "execution_authorized": False,
            }],
            "assumptions": [
                "Weight memory is an estimator from model parameter count and declared bit packing; it excludes activations, optimizer state, runtime workspace, fragmentation, and shared memory.",
                "The synthetic tensor MSE proxy does not estimate task quality and selects no quality winner.",
                "Compiler identity and target hardware are operator-declared; no model artifact was compiled or loaded.",
            ],
            "metrics": [
                {"metric": "synthetic_output_mse", "unit": "MSE", "availability": "available", "value": recipe["synthetic_output_mse"], "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "estimated_weight_memory", "unit": "GB", "availability": "available", "value": recipe["estimated_weight_memory_gb"], "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "task_quality", "unit": "ratio", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No pinned task suite was executed against this recipe on the named target."},
                {"metric": "compile_success", "unit": "boolean", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No target compiler was invoked."},
            ],
            "verification_plan": [
                "Recheck checkpoint, calibration data, and task suite hashes against their source-pinned EvidenceBundle entries.",
                "Compile the exact recipe with the named compiler and record the artifact digest and compiler output.",
                "Run original precision, default quantization, and selected recipe on the same named target and task suite.",
                "Measure task quality, structured-output validity, compile success, latency, peak memory, and calibration time; leave unavailable metrics unknown.",
                "Hold the DecisionReceipt unless independent review confirms the preregistered quality floor and target resource bounds.",
            ],
            "deployment_ref": None,
        })
    if sum(1 for candidate in candidates if candidate["components"][0]["simulated_feasible"]) < 2:
        raise HTTPException(422, "Fewer than two precision recipes fit the simulated weight-memory budget; no comparative plan can be compiled")
    return candidates, simulated_verdicts


def build_edge_candidates(
    profile: dict[str, Any],
    workload: dict[str, Any],
    declared_flash_kb: float,
    declared_sram_kb: float,
    declared_latency_ms: float,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Evaluate edge deployment combinations and build estimate-only candidate dicts."""
    candidates: list[dict[str, Any]] = []
    simulated_verdicts: dict[str, str] = {}
    for patch in (False, True):
        for in_place in (False, True):
            result = solve_edge_deployment(
                flash_budget_kb=declared_flash_kb,
                sram_budget_kb=declared_sram_kb,
                latency_budget_ms=declared_latency_ms,
                input_resolution=profile["input_resolution"],
                num_target_devices=profile["num_target_devices"],
                enable_patch_inference=patch,
                enable_tinyengine_inplace=in_place,
            )
            key = f"patch-{int(patch)}-inplace-{int(in_place)}"
            candidate_id = "candidate-edge-" + hashlib.sha256(key.encode()).hexdigest()[:16]
            feasible = bool(result["fits_sram"] and result["fits_latency"] and result["weights_flash_kb"] <= declared_flash_kb)
            verdict = "SIMULATED_BUDGET_FIT" if feasible else "SIMULATED_BUDGET_OVER_LIMIT"
            simulated_verdicts[candidate_id] = verdict
            candidates.append({
                "candidate_id": candidate_id,
                "components": [{
                    "kind": "simulated_edge_plan",
                    "board_id": profile["board_id"],
                    "target_identity_verified": False,
                    "compiler_id": profile["compiler_id"],
                    "compiler_version": profile["compiler_version"],
                    "model_artifact_sha256": profile["model_artifact_sha256"],
                    "sensor_workload_sha256": profile["sensor_workload_sha256"],
                    "task_evaluation_ref": workload["task_evaluation_ref"],
                    "patch_inference": patch,
                    "tinyengine_inplace": in_place,
                    "simulated_feasible": feasible,
                    "simulated_planner_verdict": verdict,
                    "execution_authorized": False,
                }],
                "assumptions": [
                    "Board and compiler labels are operator-declared and have not been independently identified.",
                    "SRAM, flash, and latency outputs are deterministic solver estimates, not target measurements.",
                    "No model was compiled, sensor loop was run, or task suite was evaluated.",
                ],
                "metrics": [
                    {"metric": "estimated_peak_sram", "unit": "KB", "availability": "available", "value": result["optimized_peak_sram_kb"], "evidence_class": "simulated", "unavailable_reason": None},
                    {"metric": "estimated_flash_weights", "unit": "KB", "availability": "available", "value": result["weights_flash_kb"], "evidence_class": "simulated", "unavailable_reason": None},
                    {"metric": "estimated_latency", "unit": "ms", "availability": "available", "value": result["estimated_latency_ms"], "evidence_class": "simulated", "unavailable_reason": None},
                    {"metric": "task_quality", "unit": "ratio", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No task suite was run on the named board."},
                    {"metric": "compile_success", "unit": "boolean", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No target compiler was invoked."},
                ],
                "verification_plan": [
                    "Verify model, sensor workload, and task suite hashes against pinned EvidenceBundle sources.",
                    "Compile the exact configuration with the identified compiler and retain the artifact digest and logs.",
                    "Run baseline and candidate on the identified board against the same sensor trace and task suite.",
                    "Measure task success, end-to-end latency and jitter, peak SRAM and flash, energy, missed deadlines, and recovery.",
                    "Hold the DecisionReceipt until independent review confirms the declared quality and resource gates.",
                ],
                "deployment_ref": None,
            })
    if sum(candidate["components"][0]["simulated_feasible"] for candidate in candidates) < 2:
        raise HTTPException(422, "Fewer than two edge configurations fit the simulated limits; no comparative plan can be compiled")
    return candidates, simulated_verdicts


def build_visual_candidates(
    profile: dict[str, Any],
    workload: dict[str, Any],
    latency_limit: float,
    vram_limit: float,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Evaluate visual/video attention and quantization combinations into estimate-only candidates."""
    params = profile["model_params_b"]
    candidates: list[dict[str, Any]] = []
    simulated_verdicts: dict[str, str] = {}
    for attention_mode in ("softmax", "sana_linear"):
        for quantized in (False, True):
            result = plan_visual_generation(
                resolution=profile["resolution"],
                dcae_factor=profile["dcae_factor"],
                attention_mode=attention_mode,
                video_frames=profile["video_frames"],
                model_params_b=float(params),
                enable_svdquant_w4a4=quantized,
                generation_paradigm=profile["generation_paradigm"],
                denoise_steps=profile["denoise_steps"],
                target_vram_gb=vram_limit,
            )
            key = f"{attention_mode}-quantized-{int(quantized)}"
            candidate_id = "candidate-visual-" + hashlib.sha256(key.encode()).hexdigest()[:16]
            feasible = bool(result["fits_target_vram"] and result["optimized_latency_ms"] <= latency_limit)
            verdict = "SIMULATED_BUDGET_FIT" if feasible else "SIMULATED_BUDGET_OVER_LIMIT"
            simulated_verdicts[candidate_id] = verdict
            candidates.append({
                "candidate_id": candidate_id,
                "components": [{
                    "kind": "simulated_visual_plan",
                    "model_id": profile["model_id"],
                    "target_device_id": profile["target_device_id"],
                    "target_identity_verified": False,
                    "runtime_id": profile["runtime_id"],
                    "runtime_version": profile["runtime_version"],
                    "model_checkpoint_sha256": profile["model_checkpoint_sha256"],
                    "input_assets_sha256": profile["input_assets_sha256"],
                    "task_evaluation_ref": workload["task_evaluation_ref"],
                    "attention_mode": attention_mode,
                    "svdquant_w4a4": quantized,
                    "simulated_feasible": feasible,
                    "simulated_planner_verdict": verdict,
                    "execution_authorized": False,
                }],
                "assumptions": [
                    "Model, target, and runtime labels are operator-declared and unverified.",
                    "VRAM and latency values are deterministic planner estimates, not rendered target measurements.",
                    "No image or video was generated and no human perceptual review or task suite was performed.",
                ],
                "metrics": [
                    {"metric": "estimated_vram", "unit": "GB", "availability": "available", "value": result["optimized_vram_gb"], "evidence_class": "simulated", "unavailable_reason": None},
                    {"metric": "estimated_latency", "unit": "ms", "availability": "available", "value": result["optimized_latency_ms"], "evidence_class": "simulated", "unavailable_reason": None},
                    {"metric": "task_quality", "unit": "ratio", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No visual task suite was run and no blind perceptual review was performed."},
                    {"metric": "compile_success", "unit": "boolean", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No target runtime or kernel was invoked."},
                ],
                "verification_plan": [
                    "Verify checkpoint, source assets, and task suite hashes against EvidenceBundle sources.",
                    "Render baseline and candidate from identical pinned prompts or clips on the identified target runtime.",
                    "Measure frame/request latency, peak memory, artifact failures, and temporal consistency.",
                    "Collect blind human review for perceptual quality and record agreement and disagreement.",
                    "Hold the DecisionReceipt until quality and target-resource gates pass independent review.",
                ],
                "deployment_ref": None,
            })
    if sum(candidate["components"][0]["simulated_feasible"] for candidate in candidates) < 2:
        raise HTTPException(422, "Fewer than two visual plans fit the simulated memory and latency limits")
    return candidates, simulated_verdicts


def build_training_candidates(
    profile: dict[str, Any],
    workload: dict[str, Any],
    mode: str,
    memory_limit: float,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Evaluate pretrain or posttrain cluster alternatives into simulation-only candidates."""
    params = profile["model_params_b"]
    candidates: list[dict[str, Any]] = []
    simulated_verdicts: dict[str, str] = {}
    if mode == "pretrain":
        variants: list[tuple[str, bool, dict[str, Any]]] = []
        for precision in ("block_fp8", "nvfp4", "bf16"):
            result = plan_cluster(
                mode=mode,
                model_params_b=float(params),
                num_gpus=profile["num_gpus"],
                gpus_per_node=profile["gpus_per_node"],
                gpu_hbm_gb=memory_limit,
                intra_node_bw_gbps=float(profile["intra_node_bw_gbps"]),
                inter_node_bw_gbps=float(profile["inter_node_bw_gbps"]),
                microbatches=profile["microbatches"],
                precision=precision,
            )
            variants.append((precision, result["estimated_hbm_per_gpu_gb"] <= memory_limit, result))
    else:
        result = plan_cluster(mode="posttrain", model_params_b=float(params), gpu_hbm_gb=memory_limit)
        variants = [
            ("full_finetune", result["full_finetune_gb"] <= memory_limit, result),
            ("lora_fp16", result["lora_fp16_gb"] <= memory_limit, result),
            ("qlora_4bit", result["qlora_4bit_gb"] <= memory_limit, result),
        ]
    for method, feasible, result in variants:
        candidate_id = "candidate-training-" + hashlib.sha256(method.encode()).hexdigest()[:16]
        verdict = "SIMULATED_MEMORY_FIT" if feasible else "SIMULATED_MEMORY_OVER_LIMIT"
        simulated_verdicts[candidate_id] = verdict
        if mode == "pretrain":
            memory_value = result["estimated_hbm_per_gpu_gb"]
            candidate_metrics = [
                {"metric": "estimated_hbm_per_gpu", "unit": "GB", "availability": "available", "value": memory_value, "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "estimated_pipeline_bubble", "unit": "%", "availability": "available", "value": result["pipeline_bubble_pct"], "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "task_quality", "unit": "ratio", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No training job or held-out task suite was executed."},
                {"metric": "step_time", "unit": "ms", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "The topology planner does not measure or estimate step time."},
            ]
        else:
            memory_key = {"full_finetune": "full_finetune_gb", "lora_fp16": "lora_fp16_gb", "qlora_4bit": "qlora_4bit_gb"}[method]
            candidate_metrics = [
                {"metric": "estimated_memory", "unit": "GB", "availability": "available", "value": result[memory_key], "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "task_quality", "unit": "ratio", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "No adaptation job or held-out task suite was executed."},
                {"metric": "convergence", "unit": "steps", "availability": "unavailable", "value": None, "evidence_class": "unavailable", "unavailable_reason": "The memory planner does not execute or measure convergence."},
            ]
        candidates.append({
            "candidate_id": candidate_id,
            "components": [{
                "kind": "simulated_training_plan",
                "mode": mode,
                "method": method,
                "model_id": profile["model_id"],
                "cluster_id": profile["cluster_id"],
                "cluster_identity_verified": False,
                "framework_id": profile["framework_id"],
                "framework_version": profile["framework_version"],
                "model_checkpoint_sha256": profile["model_checkpoint_sha256"],
                "dataset_split_sha256": profile["dataset_split_sha256"],
                "task_evaluation_ref": workload["task_evaluation_ref"],
                "simulated_feasible": feasible,
                "simulated_planner_verdict": verdict,
                "execution_authorized": False,
            }],
            "assumptions": [
                "Cluster and framework labels are operator-declared and have not been independently verified.",
                "Memory, topology, and pipeline outputs are deterministic estimates, not cluster observations.",
                "No dataset was read, training/adaptation job launched, or held-out evaluation executed.",
            ],
            "metrics": candidate_metrics,
            "verification_plan": [
                "Verify checkpoint, dataset split, task suite, cluster, and framework identities and hashes.",
                "Run bounded baseline and candidate jobs against the same data split and preregistered task suite.",
                "Measure held-out quality, convergence, step time, peak memory, communication, checkpoint recovery, and spend or energy.",
                "Repeat or use a preregistered variance plan and retain per-case outcomes and job provenance.",
                "Hold the DecisionReceipt until independent review confirms quality and resource gates.",
            ],
            "deployment_ref": None,
        })
    minimum_feasible = 2 if mode == "pretrain" else 1
    if sum(candidate["components"][0]["simulated_feasible"] for candidate in candidates) < minimum_feasible:
        raise HTTPException(422, f"Fewer than {minimum_feasible} training alternatives fit the simulated memory limit")
    return candidates, simulated_verdicts


def parse_serving_compile_profile(mission: dict[str, Any]) -> dict[str, Any]:
    """Validate a serving MissionSpec workload profile and return MissionCompileRequest kwargs."""
    if not mission["workload"].get("task_evaluation_ref"):
        raise HTTPException(422, "Serving MissionSpec requires a task_evaluation_ref before planning")
    required_task_quality_floor(mission)

    workload = mission["workload"]
    profile = workload["profile"]
    if profile.get("profile_version") != "rooflineos.serving.v1":
        raise HTTPException(422, "Serving workload profile_version must be rooflineos.serving.v1")
    if not isinstance(profile.get("task_evaluation_sha256"), str) or not _SHA256_RE.fullmatch(profile["task_evaluation_sha256"]):
        raise HTTPException(422, "Serving workload profile must pin task_evaluation_sha256")
    required_profile = {"hardware_id", "model_params_b", "num_devices", "task_evaluation_case_count"}
    missing = sorted(required_profile.difference(profile))
    if missing:
        raise HTTPException(422, f"Serving workload profile is missing required fields: {', '.join(missing)}")
    case_count = profile["task_evaluation_case_count"]
    if isinstance(case_count, bool) or not isinstance(case_count, int) or not 1 <= case_count <= 10000:
        raise HTTPException(422, "Serving workload task_evaluation_case_count must be an integer from 1 through 10000")
    if profile.get("modality", "llm") != "llm":
        raise HTTPException(422, "This first serving contract path currently supports llm modality only")
    if profile["hardware_id"] not in HARDWARE_CATALOG:
        raise HTTPException(422, f"Unsupported hardware_id: {profile['hardware_id']}")
    return {
        "name": mission["title"],
        "modality": "llm",
        "model_params_b": profile["model_params_b"],
        "hardware_id": profile["hardware_id"],
        "num_devices": profile["num_devices"],
        "slo_ttft_ms": required_slo(mission, {"ttft_ms", "time_to_first_token_ms"}),
        "slo_tpot_ms": required_slo(mission, {"tpot_ms", "time_per_output_token_ms"}),
        "outlier_magnitude_x": profile.get("outlier_magnitude_x", 50.0),
        "target_bits": profile.get("target_bits", 4),
        "context_tokens": profile.get("context_tokens", 131072),
    }


def build_serving_candidates(
    compared: dict[str, Any],
    task_evaluation_ref: str,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Build serving PlanBundle candidates and simulated verdicts from hardware comparison rows."""
    candidates: list[dict[str, Any]] = []
    simulated_verdicts: dict[str, str] = {}
    for row in compared["candidates"]:
        candidate_id = f"candidate-{row['hardware_id']}"
        simulated_verdicts[candidate_id] = row["verdict"]
        candidates.append({
            "candidate_id": candidate_id,
            "components": [{
                "kind": "simulated_serving_plan",
                "hardware_id": row["hardware_id"],
                "hardware_name": row["hardware_name"],
                "task_evaluation_ref": task_evaluation_ref,
                "simulated_feasible": row["verdict"] == "SIMULATED_FEASIBLE",
                "simulated_planner_verdict": row["verdict"],
                "hysteresis": row["hysteresis"],
                "kill_criterion": row["kill_criterion"],
            }],
            "assumptions": [
                "Estimates come from RooflineOS analytical and simulated physics kernels.",
                "No target hardware or user task evaluation was run during compilation.",
            ],
            "metrics": [
                {"metric": "hourly_fleet_cost", "unit": "USD/hour", "availability": "available", "value": row["hourly_fleet_usd"], "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "roofline_b1_utilization", "unit": "%", "availability": "available", "value": row["roofline_b1_util_pct"], "evidence_class": "simulated", "unavailable_reason": None},
                {"metric": "free_kv_or_activation_memory", "unit": "GB", "availability": "available", "value": row["free_kv_or_act_gb"], "evidence_class": "simulated", "unavailable_reason": None},
            ],
            "verification_plan": [
                "Package the selected candidate and pin the generated artifact hashes.",
                "Run the MissionSpec task evaluation and verify task-quality requirements.",
                "Measure TTFT, TPOT, goodput, cost, and failure behavior on an explicitly selected target.",
                "Require human approval before any staged or production operation.",
            ],
            "deployment_ref": None,
        })
    return candidates, simulated_verdicts


def build_task_evaluation_report(
    report_payload: dict[str, Any],
    durations: list[float],
    case_count: int,
    *,
    runtime_timing_measured: bool,
) -> tuple[str, dict[str, Any], dict[str, Any], str]:
    """Assemble the canonical task evaluation report, latency summary, and SHA-256 digest."""
    report_origin = "rooflineos_task_evaluator" if runtime_timing_measured else "operator_import"
    report = dict(report_payload)
    report["report_origin"] = report_origin
    report["report_origin_verified"] = False
    latency_summary = build_latency_summary(
        durations, case_count, runtime_timing_measured=runtime_timing_measured
    )
    report["latency_summary"] = latency_summary
    report_sha256 = canonical_sha256(report, ensure_ascii=False)
    return report_origin, report, latency_summary, report_sha256


def build_task_evaluation_experiment_run(
    *,
    run_id: str,
    started: datetime,
    revision: str,
    mission_ref: str,
    plan_id: str,
    artifact_id: str,
    report_sha256: str,
    report_origin: str,
    report_attestation: dict[str, Any] | None,
    report: dict[str, Any],
    latency_summary: dict[str, Any],
    durations: list[float],
    score: float,
    quality_floor: float,
    quality_passed: bool,
    case_count: int,
    runtime_timing_measured: bool,
    idempotency_digest: str,
    wall_time_seconds: float,
    principal: Principal,
    candidate_id: str,
    task_evaluation_ref: str,
    suite_sha256: str,
    target_id: str,
    evaluator_revision: str,
    model_id: str | None,
    target_origin: str | None,
    transcript_sha256: str | None,
    telemetry_mode: str | None,
) -> dict[str, Any]:
    """Build the ExperimentRun contract for an imported or executed task evaluation."""
    run: dict[str, Any] = {
        "contract_type": "ExperimentRun",
        "contract_version": "1.0.0",
        "id": run_id,
        "created_at": started.isoformat(),
        "producer": build_producer_metadata(revision),
        "mission_ref": mission_ref,
        "plan_ref": plan_id,
        "status": "passed" if quality_passed else "failed",
        "environment": {"mode": "external_observation", "host": {"target_id": target_id}},
        "budgets": {
            "wall_time_seconds": wall_time_seconds,
            "tokens": None,
            "tool_calls": case_count if model_id else 0,
            "cost_usd": None,
        },
        "verifiers": [
            {"name": "task_suite_matches_mission", "status": "passed", "result_ref": task_evaluation_ref},
            {"name": "task_quality_floor", "status": "passed" if quality_passed else "failed", "result_ref": None},
        ],
        "artifacts": [{"artifact_id": artifact_id, "sha256": report_sha256, "media_type": "application/json"}],
        "observations": [
            {
                "metric": "task_quality",
                "unit": "ratio",
                "availability": "available",
                "value": score,
                "evidence_class": "operator_supplied",
                "evidence_refs": [artifact_id],
                "unavailable_reason": None,
            },
            (
                {
                    "metric": "evaluator_client_round_trip_p95",
                    "unit": "ms",
                    "availability": "available",
                    "value": latency_summary["p95_ms"],
                    "evidence_class": latency_summary["evidence_class"],
                    "evidence_refs": [artifact_id],
                    "unavailable_reason": None,
                }
                if durations
                else {
                    "metric": "evaluator_client_round_trip_p95",
                    "unit": "ms",
                    "availability": "unavailable",
                    "value": None,
                    "evidence_class": "unavailable",
                    "evidence_refs": [],
                    "unavailable_reason": "No per-case client wall-clock durations were supplied.",
                }
            ),
        ],
        "attempt": 1,
        "extensions": {
            "rooflineos": {
                "candidate_id": candidate_id,
                "task_evaluation_ref": task_evaluation_ref,
                "suite_sha256": suite_sha256,
                "evaluator_revision": evaluator_revision,
                "operator_supplied_report": report_origin == "operator_import",
                "report_origin": report_origin,
                "report_origin_verified": False,
                **({"report_attestation": report_attestation} if report_attestation else {}),
                "target_identity_verified": False,
                "operator_authentication": {
                    "mechanism": "jwt_rs256",
                    "credential_validated": True,
                    "issuer": principal.issuer,
                    "audience": principal.audience,
                    "subject": principal.subject,
                    "tenant_id": principal.tenant_id,
                    "roles": list(principal.roles),
                    "scopes": list(principal.scopes),
                    "signed_subject_claim_verified": True,
                    "individual_identity_verified": False,
                    "tenant_isolation_enforced": False,
                },
                "quality_floor": quality_floor,
                "case_count": case_count,
                "runtime_timing_measured": runtime_timing_measured,
                "latency_summary": latency_summary,
                "idempotency_key_sha256": idempotency_digest,
                "telemetry_mode": (
                    "allowlisted_openai_compatible_task_run"
                    if runtime_timing_measured
                    else "operator_supplied_task_report"
                ),
                "wall_time_scope": (
                    "bounded_runtime_evaluation_plus_report_validation"
                    if model_id
                    else "report_validation_and_record_construction_only"
                ),
                "operator_report": report,
            }
        },
    }
    runtime_metadata = {
        key: value
        for key, value in {
            "model_id": model_id,
            "target_origin": target_origin,
            "target_identity_verified": False if model_id else None,
            "transcript_sha256": transcript_sha256,
            "telemetry_mode": telemetry_mode,
            "task_score": score if model_id else None,
        }.items()
        if value is not None
    }
    if runtime_metadata:
        run["extensions"]["rooflineos"].update(runtime_metadata)
    return run


def build_task_evaluation_decision_receipt(
    *,
    decision_id: str,
    revision: str,
    mission_ref: str,
    plan_id: str,
    run_id: str,
    report_sha256: str,
) -> dict[str, Any]:
    """Build the non-authorizing hold DecisionReceipt for a task evaluation run."""
    return {
        "contract_type": "DecisionReceipt",
        "contract_version": "1.0.0",
        "id": decision_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": build_producer_metadata(revision),
        "mission_ref": mission_ref,
        "plan_ref": plan_id,
        "run_refs": [run_id],
        "decision": "hold",
        "rationale": "The signed operator identity does not authenticate the evaluator runtime or target model; require human review and supported target telemetry.",
        "gate_status": "human_review_required",
        "approvals": [],
        "claims_allowed": False,
        "extensions": {"rooflineos": {"execution_authorized": False, "task_report_sha256": report_sha256}},
    }


def build_task_evaluation_execution_summary(
    *,
    telemetry_mode: str | None,
    score: float | None,
    transcript_sha256: str | None,
    latency_summary: dict[str, Any] | None,
) -> dict[str, Any]:
    """Build the execution summary payload returned by /run-task-evaluation."""
    return {
        "telemetry_mode": telemetry_mode,
        "target_identity_verified": False,
        "score": score,
        "transcript_sha256": transcript_sha256,
        "latency_summary": latency_summary,
        "claims_allowed": False,
    }


def build_in_process_experiment_run(
    *,
    run_id: str,
    started: datetime,
    revision: str,
    mission_ref: str,
    plan_id: str,
    execution_id: str,
    execution_plan_sha256: str,
    candidate_id: str,
    key_digest: str,
    attempt: int,
    timeout_seconds: int,
    observations: list[dict[str, Any]],
    verifiers: list[dict[str, Any]],
    report: Any,
    wall_time_seconds: float,
) -> dict[str, Any]:
    """Build the ExperimentRun contract for bounded in-process router verification."""
    return {
        "contract_type": "ExperimentRun",
        "contract_version": "1.0.0",
        "id": run_id,
        "created_at": started.isoformat(),
        "producer": build_producer_metadata(revision),
        "mission_ref": mission_ref,
        "plan_ref": plan_id,
        "status": "passed" if report is not None and all(item["status"] == "passed" for item in verifiers) else "failed",
        "environment": {"mode": "in_process_proxy", "host": None},
        "budgets": {"wall_time_seconds": timeout_seconds, "tokens": None, "tool_calls": 1, "cost_usd": None},
        "verifiers": verifiers,
        "artifacts": [],
        "observations": observations,
        "attempt": attempt,
        "extensions": {
            "rooflineos": {
                "candidate_id": candidate_id,
                "idempotency_key_sha256": key_digest,
                "execution_plan_ref": execution_id,
                "execution_plan_sha256": execution_plan_sha256,
                "telemetry_mode": "in_process_mock_router",
                "actual_resource_use": {
                    "wall_time_seconds": round(wall_time_seconds, 6),
                    "requests": report.total_requests if report is not None else None,
                    "tool_calls": 1,
                    "provider_calls": 0,
                    "external_writes": 0,
                    "evidence_class": "in_process",
                },
            }
        },
    }


def build_in_process_decision_receipt(
    *,
    decision_id: str,
    revision: str,
    mission_ref: str,
    plan_id: str,
    run_id: str,
    execution_id: str,
    execution_plan_sha256: str,
    run_passed: bool,
    failure: str | None,
) -> dict[str, Any]:
    """Build the non-authorizing hold DecisionReceipt for bounded in-process verification."""
    receipt_rationale = (
        "The bounded in-process mock-router checks passed. This run does not evaluate the user task or measure target hardware; hold for task evaluation and supported target telemetry."
        if run_passed
        else (failure or "One or more in-process mock-router verifiers failed; preserve this run and hold for review.")
    )
    return {
        "contract_type": "DecisionReceipt",
        "contract_version": "1.0.0",
        "id": decision_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": build_producer_metadata(revision),
        "mission_ref": mission_ref,
        "plan_ref": plan_id,
        "run_refs": [run_id],
        "decision": "hold",
        "rationale": receipt_rationale,
        "gate_status": "incomplete" if run_passed else "failed",
        "approvals": [],
        "claims_allowed": False,
        "extensions": {
            "rooflineos": {
                "execution_plan_ref": execution_id,
                "execution_plan_sha256": execution_plan_sha256,
                "execution_authorized": False,
            }
        },
    }


def verify_review_bundle_lineage(
    *,
    plan_id: str,
    plan: dict[str, Any],
    plan_record: dict[str, Any],
    mission: dict[str, Any],
    mission_record: dict[str, Any],
    evidence_refs: list[str],
    evidence_bundles: list[dict[str, Any]],
) -> None:
    """Verify hash lineage, parent references, and review-only invariants of a persisted review bundle."""
    if (
        plan.get("id") != plan_id
        or plan.get("mission_sha256") != canonical_sha256(mission)
        or mission.get("id") != plan.get("mission_ref")
        or not {mission.get("id"), *evidence_refs}.issubset(set(plan_record["parent_ids"]))
        or not set(evidence_refs).issubset(set(mission_record["parent_ids"]))
        or mission.get("risk_class", "analysis") not in {"analysis", "sandbox_experiment"}
    ):
        raise HTTPException(409, "Persisted contract lineage does not match the PlanBundle")
    evidence_hashes = plan.get("extensions", {}).get("rooflineos", {}).get("evidence_bundle_sha256", {})
    if set(evidence_hashes) != set(evidence_refs):
        raise HTTPException(409, "Persisted PlanBundle evidence reference set does not match MissionSpec")
    for evidence in evidence_bundles:
        if evidence_hashes.get(evidence["id"]) != canonical_sha256(evidence):
            raise HTTPException(409, f"Persisted EvidenceBundle digest does not match PlanBundle: {evidence['id']}")
    for contract in [mission, plan, *evidence_bundles]:
        error = contract_validation_error(contract)
        if error:
            raise HTTPException(409, f"Persisted review contract is invalid: {error}")
    if plan.get("selected_candidate_id") is not None or plan.get("approval_required") is not True:
        raise HTTPException(409, "Only an unselected approval-required PlanBundle can be exported for review")
    if plan.get("extensions", {}).get("rooflineos", {}).get("claims_allowed") is not False:
        raise HTTPException(409, "Review package cannot include claim authorization")
