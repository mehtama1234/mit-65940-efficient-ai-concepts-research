"""Unified Mission Compiler router (/api/v1/mission/*)."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

from fastapi import APIRouter, Cookie, Header, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field, ValidationError as PydanticValidationError

from app.config import BACKEND_ROOT, DB_PATH, HARDWARE_CATALOG
from app.db import append_platform_contracts, log_simulation_run, platform_contract_records, platform_contracts_by_parent
from app.services.live_adapter import parse_prometheus_text
from app.services.mission_compiler import (
    MISSION_PRESETS,
    build_contract_review_bundle_zip,
    build_mission_bundle_zip,
    compare_hardware_for_mission,
    compile_mission,
)
from app.physics.compression import evaluate_quant_recipes
from app.physics.edge import solve_edge_deployment
from app.physics.cluster import plan_cluster
from app.physics.visual import plan_visual_generation
from app.services.platform_contracts import contract_validation_error, producer_revision
from app.services.task_evaluator import TaskEvaluationError, execute_task_suite, validate_suite, validate_task_evaluation_target
from app.services.identity import Principal, require_principal
from app.services.report_attestation import ReportAttestationConfigurationError, sign_report_attestation
from app.services.router_fleet import normalize_target

router = APIRouter(prefix="/api/v1/mission", tags=["mission"])
IN_PROCESS_VERIFY_TIMEOUT_SECONDS = 10
IN_PROCESS_VERIFY_MAX_REQUESTS = 304
IN_PROCESS_VERIFY_MAX_BODY_BYTES = 512


def _linear_percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    value = ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    return round(value, 3)


class MissionCompileRequest(BaseModel):
    name: str = "Enterprise 70B Coding-Agent Fleet"
    modality: str = "llm"
    model_params_b: float = Field(default=70.0, ge=0.001, le=1000.0)
    hardware_id: str = "h100_sxm_80gb"
    num_devices: int = Field(default=8, ge=1, le=512)
    slo_ttft_ms: float = Field(default=500.0, ge=5.0, le=10000.0)
    slo_tpot_ms: float = Field(default=35.0, ge=5.0, le=500.0)
    outlier_magnitude_x: float = Field(default=50.0, ge=1.0, le=200.0)
    target_bits: int = Field(default=4, ge=2, le=8)
    context_tokens: int = Field(default=131072, ge=64, le=1048576)


class ContractMissionRequest(BaseModel):
    mission_spec: dict
    evidence_bundles: list[dict] = Field(min_length=1, max_length=20)


class ContractProxyVerificationRequest(BaseModel):
    candidate_id: str = Field(min_length=1, max_length=160)
    idempotency_key: str = Field(min_length=1, max_length=160)


class TaskEvaluationCaseResult(BaseModel):
    model_config = {"extra": "forbid"}

    case_id: str = Field(min_length=1, max_length=160)
    passed: bool
    output_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    request_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    target_attestation: str | None = Field(default=None, max_length=8192)
    duration_ms: float | None = Field(default=None, ge=0, le=60_000)
    error: str | None = Field(default=None, max_length=500)


class TaskEvaluationImportRequest(BaseModel):
    """A bounded, operator-supplied task report; never treated as authenticated measurement."""

    model_config = {"extra": "forbid"}

    candidate_id: str = Field(min_length=1, max_length=160)
    idempotency_key: str = Field(min_length=1, max_length=160)
    task_evaluation_ref: str = Field(min_length=1, max_length=500)
    suite_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    target_id: str = Field(min_length=1, max_length=200)
    evaluator_revision: str = Field(min_length=1, max_length=160)
    results: list[TaskEvaluationCaseResult] = Field(min_length=1, max_length=10000)
    model_id: str | None = Field(default=None, min_length=1, max_length=200)
    target_origin: str | None = Field(default=None, min_length=1, max_length=500)
    target_challenge: str | None = Field(default=None, min_length=32, max_length=200)
    transcript_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    telemetry_mode: str | None = Field(default=None, min_length=1, max_length=100)
    evaluation_wall_time_seconds: float | None = Field(default=None, gt=0, le=60)


class TaskEvaluationRunRequest(BaseModel):
    model_config = {"extra": "forbid"}

    candidate_id: str = Field(min_length=1, max_length=160)
    idempotency_key: str = Field(min_length=1, max_length=160)
    suite: dict
    target_url: str = Field(min_length=1, max_length=2048)
    target_id: str = Field(min_length=1, max_length=200)
    model_id: str = Field(min_length=1, max_length=200)


@router.get("/presets")
def get_presets() -> dict:
    return {"presets": list(MISSION_PRESETS.values())}


def _required_slo(mission: dict, names: set[str]) -> float:
    matches = [c for c in mission["constraints"] if c["name"].strip().lower() in names]
    if len(matches) != 1 or matches[0]["operator"] != "lte" or matches[0]["unit"].lower() != "ms":
        raise HTTPException(422, f"MissionSpec must declare one lte millisecond constraint for {sorted(names)[0]}")
    value = matches[0]["value"]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise HTTPException(422, f"MissionSpec constraint {matches[0]['name']} must have a positive numeric value")
    return float(value)


def _required_task_quality_floor(mission: dict) -> float:
    matches = [c for c in mission["constraints"] if c["name"].strip().lower() == "task_quality"]
    if len(matches) != 1 or matches[0]["operator"] != "gte" or matches[0]["unit"].lower() != "ratio":
        raise HTTPException(422, "MissionSpec must declare one gte task_quality constraint in ratio units")
    value = matches[0]["value"]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise HTTPException(422, "MissionSpec task_quality constraint must be a ratio from 0 through 1")
    return float(value)


def _compile_precision_contract_plan(mission: dict, evidence_bundles: list[dict], principal: Principal) -> dict:
    """Compile an evidence-pinned, non-executing precision PlanBundle."""
    workload = mission["workload"]
    profile = workload["profile"]
    required = {
        "profile_version", "model_family", "modality", "hardware_id", "model_params_b",
        "num_devices", "target_bits", "alpha", "outlier_magnitude_x", "source_checkpoint_sha256",
        "calibration_data_sha256", "task_evaluation_sha256", "task_evaluation_case_count",
        "compiler_id", "compiler_version",
    }
    extra, missing = set(profile).difference(required), required.difference(profile)
    if extra:
        raise HTTPException(422, f"Precision workload profile has unsupported fields: {', '.join(sorted(extra))}")
    if missing:
        raise HTTPException(422, f"Precision workload profile is missing fields: {', '.join(sorted(missing))}")
    if profile["profile_version"] != "rooflineos.precision.v1":
        raise HTTPException(422, "Precision workload profile_version must be rooflineos.precision.v1")
    if not isinstance(profile["model_family"], str) or profile["model_family"] not in {"llm_70b", "llm_32b", "diffusion_8b"}:
        raise HTTPException(422, "Precision model_family is not supported by the bounded recipe estimator")
    if not isinstance(profile["modality"], str) or profile["modality"] not in {"llm", "vlm", "diffusion"}:
        raise HTTPException(422, "Precision modality must be llm, vlm, or diffusion")
    if profile["hardware_id"] not in HARDWARE_CATALOG or profile["hardware_id"] == "cortex_m7_256kb":
        raise HTTPException(422, f"Unsupported precision hardware_id: {profile['hardware_id']}")
    for key in ("source_checkpoint_sha256", "calibration_data_sha256", "task_evaluation_sha256"):
        if not isinstance(profile[key], str) or not re.fullmatch(r"[a-f0-9]{64}", profile[key]):
            raise HTTPException(422, f"Precision workload profile must pin {key}")
    case_count = profile["task_evaluation_case_count"]
    if isinstance(case_count, bool) or not isinstance(case_count, int) or not 1 <= case_count <= 10000:
        raise HTTPException(422, "Precision task_evaluation_case_count must be an integer from 1 through 10000")
    if (not isinstance(profile["compiler_id"], str) or not profile["compiler_id"].strip()
            or len(profile["compiler_id"]) > 160 or not isinstance(profile["compiler_version"], str)
            or not profile["compiler_version"].strip() or len(profile["compiler_version"]) > 160):
        raise HTTPException(422, "Precision compiler_id and compiler_version must be pinned labels")
    for key, minimum, maximum in (("model_params_b", 0.001, 1000.0), ("alpha", 0.0, 1.0), ("outlier_magnitude_x", 1.0, 200.0)):
        value = profile[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= maximum:
            raise HTTPException(422, f"Precision profile {key} must be between {minimum} and {maximum}")
    if isinstance(profile["num_devices"], bool) or not isinstance(profile["num_devices"], int) or not 1 <= profile["num_devices"] <= 512:
        raise HTTPException(422, "Precision profile num_devices must be an integer from 1 through 512")
    if isinstance(profile["target_bits"], bool) or not isinstance(profile["target_bits"], int) or not 2 <= profile["target_bits"] <= 8:
        raise HTTPException(422, "Precision profile target_bits must be an integer from 2 through 8")
    if not workload.get("task_evaluation_ref"):
        raise HTTPException(422, "Precision MissionSpec requires a task_evaluation_ref before planning")
    _required_task_quality_floor(mission)
    memory_limits = [item for item in mission["constraints"]
                     if item["name"].strip().lower() == "weight_memory_gb"]
    if (len(memory_limits) != 1 or memory_limits[0]["operator"] != "lte"
            or memory_limits[0]["unit"].strip().lower() != "gb"
            or isinstance(memory_limits[0]["value"], bool)
            or not isinstance(memory_limits[0]["value"], (int, float))
            or memory_limits[0]["value"] <= 0):
        raise HTTPException(422, "Precision MissionSpec must declare one positive lte weight_memory_gb constraint")

    refs = set(mission["evidence_bundle_refs"])
    bundles = {bundle["id"]: bundle for bundle in evidence_bundles}
    if not refs or refs != refs.intersection(bundles):
        raise HTTPException(422, "Every precision MissionSpec evidence_bundle_ref must resolve to a supplied EvidenceBundle")
    source_hashes = {
        source.get("sha256")
        for bundle_id in refs for source in bundles[bundle_id].get("sources", [])
        if isinstance(source, dict)
    }
    required_hashes = {
        profile["source_checkpoint_sha256"], profile["calibration_data_sha256"],
        profile["task_evaluation_sha256"],
    }
    if not required_hashes.issubset(source_hashes):
        raise HTTPException(422, "Precision checkpoint, calibration data, and task suite hashes must resolve to pinned EvidenceBundle sources")

    try:
        recipes = evaluate_quant_recipes(
            model_family=profile["model_family"], modality=profile["modality"],
            outlier_magnitude_x=float(profile["outlier_magnitude_x"]),
            target_bits=profile["target_bits"], alpha=float(profile["alpha"]),
        )
    except (TypeError, ValueError) as exc:
        raise HTTPException(422, f"Precision recipe estimates could not be computed: {exc}") from exc

    memory_budget_gb = min(float(memory_limits[0]["value"]), HARDWARE_CATALOG[profile["hardware_id"]]["hbm_gb"])
    target = HARDWARE_CATALOG[profile["hardware_id"]]
    mission_bytes = json.dumps(mission, sort_keys=True, separators=(",", ":")).encode()
    evidence_digests = {
        bundle_id: hashlib.sha256(json.dumps(bundles[bundle_id], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        for bundle_id in sorted(refs)
    }
    mission_sha256 = hashlib.sha256(mission_bytes).hexdigest()
    plan_seed = json.dumps({
        "mission_sha256": mission_sha256, "evidence_bundle_sha256": evidence_digests,
        "compiler": producer_revision(), "precision_profile": profile,
    }, sort_keys=True, separators=(",", ":")).encode()
    plan_id = "plan:" + hashlib.sha256(plan_seed).hexdigest()[:32]
    candidates = []
    simulated_verdicts = {}
    for recipe in recipes["recipes"]:
        candidate_id = "candidate-precision-" + hashlib.sha256(recipe["method"].encode()).hexdigest()[:16]
        weight_fit = recipe["estimated_weight_memory_gb"] <= memory_budget_gb
        verdict = "SIMULATED_WEIGHT_FIT" if weight_fit else "SIMULATED_WEIGHT_OVER_BUDGET"
        simulated_verdicts[candidate_id] = verdict
        candidates.append({
            "candidate_id": candidate_id,
            "components": [{
                "kind": "simulated_precision_recipe", "hardware_id": profile["hardware_id"],
                "hardware_name": target["name"], "recipe_method": recipe["method"],
                "kernel_config": recipe["kernel_config"],
                "source_checkpoint_sha256": profile["source_checkpoint_sha256"],
                "calibration_data_sha256": profile["calibration_data_sha256"],
                "task_evaluation_ref": workload["task_evaluation_ref"],
                "compiler_id": profile["compiler_id"], "compiler_version": profile["compiler_version"],
                "simulated_feasible": weight_fit, "simulated_planner_verdict": verdict,
                "task_quality_status": "unknown", "execution_authorized": False,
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
    plan = {
        "contract_type": "PlanBundle", "contract_version": "1.0.0", "id": plan_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": mission["id"], "mission_sha256": mission_sha256,
        "candidates": candidates, "selected_candidate_id": None, "approval_required": True,
        "extensions": {"rooflineos": {
            "telemetry_mode": "simulated_precision_recipe_planner", "claims_allowed": False,
            "execution_authorized": False, "target_identity_verified": False,
            "evidence_bundle_sha256": evidence_digests, "simulated_verdicts": simulated_verdicts,
        }},
    }
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid precision PlanBundle: {error}")
    prior_plans = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_plan = next((item for item in reversed(prior_plans) if item["contract_type"] == "PlanBundle"), None)
    if prior_plan is not None:
        return prior_plan["contract"]
    records = [(bundles[bundle_id], []) for bundle_id in sorted(refs)]
    records.extend([(mission, sorted(refs)), (plan, [mission["id"], *sorted(refs)])])
    try:
        append_platform_contracts(records, owner_tenant_id=principal.tenant_id,
                                  created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append precision platform contracts; no plan was returned") from exc
    return plan


def _compile_edge_contract_plan(mission: dict, evidence_bundles: list[dict], principal: Principal) -> dict:
    """Compile declared edge constraints into held, estimate-only alternatives."""
    workload = mission["workload"]
    profile = workload["profile"]
    required = {
        "profile_version", "board_id", "compiler_id", "compiler_version", "model_artifact_sha256",
        "sensor_workload_sha256", "task_evaluation_sha256", "task_evaluation_case_count",
        "flash_budget_kb", "sram_budget_kb", "latency_budget_ms", "input_resolution", "num_target_devices",
    }
    extra, missing = set(profile).difference(required), required.difference(profile)
    if extra:
        raise HTTPException(422, f"Edge workload profile has unsupported fields: {', '.join(sorted(extra))}")
    if missing:
        raise HTTPException(422, f"Edge workload profile is missing fields: {', '.join(sorted(missing))}")
    if profile["profile_version"] != "rooflineos.edge.v1":
        raise HTTPException(422, "Edge workload profile_version must be rooflineos.edge.v1")
    for key in ("board_id", "compiler_id", "compiler_version"):
        value = profile[key]
        if not isinstance(value, str) or not value.strip() or len(value) > 160:
            raise HTTPException(422, f"Edge workload profile {key} must be a bounded declared label")
    for key in ("model_artifact_sha256", "sensor_workload_sha256", "task_evaluation_sha256"):
        if not isinstance(profile[key], str) or not re.fullmatch(r"[a-f0-9]{64}", profile[key]):
            raise HTTPException(422, f"Edge workload profile must pin {key}")
    case_count = profile["task_evaluation_case_count"]
    if isinstance(case_count, bool) or not isinstance(case_count, int) or not 1 <= case_count <= 10000:
        raise HTTPException(422, "Edge task_evaluation_case_count must be an integer from 1 through 10000")
    for key, minimum, maximum in (
        ("flash_budget_kb", 64.0, 16384.0), ("sram_budget_kb", 32.0, 4096.0),
        ("latency_budget_ms", 5.0, 1000.0),
    ):
        value = profile[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= maximum:
            raise HTTPException(422, f"Edge profile {key} must be between {minimum:g} and {maximum:g}")
    for key, minimum, maximum in (("input_resolution", 64, 512), ("num_target_devices", 1, 200)):
        value = profile[key]
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
            raise HTTPException(422, f"Edge profile {key} must be an integer from {minimum} through {maximum}")
    if not workload.get("task_evaluation_ref"):
        raise HTTPException(422, "Edge MissionSpec requires a task_evaluation_ref before planning")
    _required_task_quality_floor(mission)
    bounds = {
        "flash_budget_kb": ("lte", "kb"), "sram_budget_kb": ("lte", "kb"),
        "latency_ms": ("lte", "ms"),
    }
    limits: dict[str, float] = {}
    for name, (operator, unit) in bounds.items():
        matches = [item for item in mission["constraints"] if item["name"].strip().lower() == name]
        if len(matches) != 1 or matches[0]["operator"] != operator or matches[0]["unit"].strip().lower() != unit:
            raise HTTPException(422, f"Edge MissionSpec must declare one lte {name} constraint in {unit} units")
        value = matches[0]["value"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise HTTPException(422, f"Edge MissionSpec {name} limit must be positive")
        limits[name] = float(value)

    refs = set(mission["evidence_bundle_refs"])
    bundles = {bundle["id"]: bundle for bundle in evidence_bundles}
    if not refs or refs != refs.intersection(bundles):
        raise HTTPException(422, "Every edge MissionSpec evidence_bundle_ref must resolve to a supplied EvidenceBundle")
    source_hashes = {
        source.get("sha256")
        for bundle_id in refs for source in bundles[bundle_id].get("sources", [])
        if isinstance(source, dict)
    }
    required_hashes = {
        profile["model_artifact_sha256"], profile["sensor_workload_sha256"], profile["task_evaluation_sha256"],
    }
    if not required_hashes.issubset(source_hashes):
        raise HTTPException(422, "Edge artifact, sensor workload, and task suite hashes must resolve to pinned EvidenceBundle sources")

    declared_flash_kb = min(float(profile["flash_budget_kb"]), limits["flash_budget_kb"])
    declared_sram_kb = min(float(profile["sram_budget_kb"]), limits["sram_budget_kb"])
    declared_latency_ms = min(float(profile["latency_budget_ms"]), limits["latency_ms"])
    mission_bytes = json.dumps(mission, sort_keys=True, separators=(",", ":")).encode()
    mission_sha256 = hashlib.sha256(mission_bytes).hexdigest()
    evidence_digests = {
        bundle_id: hashlib.sha256(json.dumps(bundles[bundle_id], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        for bundle_id in sorted(refs)
    }
    plan_seed = json.dumps({
        "mission_sha256": mission_sha256, "evidence_bundle_sha256": evidence_digests,
        "compiler": producer_revision(), "edge_profile": profile,
    }, sort_keys=True, separators=(",", ":")).encode()
    plan_id = "plan:" + hashlib.sha256(plan_seed).hexdigest()[:32]
    candidates = []
    simulated_verdicts = {}
    for patch in (False, True):
        for in_place in (False, True):
            result = solve_edge_deployment(
                flash_budget_kb=declared_flash_kb, sram_budget_kb=declared_sram_kb,
                latency_budget_ms=declared_latency_ms, input_resolution=profile["input_resolution"],
                num_target_devices=profile["num_target_devices"], enable_patch_inference=patch,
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
                    "kind": "simulated_edge_plan", "board_id": profile["board_id"],
                    "target_identity_verified": False, "compiler_id": profile["compiler_id"],
                    "compiler_version": profile["compiler_version"],
                    "model_artifact_sha256": profile["model_artifact_sha256"],
                    "sensor_workload_sha256": profile["sensor_workload_sha256"],
                    "task_evaluation_ref": workload["task_evaluation_ref"],
                    "patch_inference": patch, "tinyengine_inplace": in_place,
                    "simulated_feasible": feasible, "simulated_planner_verdict": verdict,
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
    plan = {
        "contract_type": "PlanBundle", "contract_version": "1.0.0", "id": plan_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": mission["id"], "mission_sha256": mission_sha256,
        "candidates": candidates, "selected_candidate_id": None, "approval_required": True,
        "extensions": {"rooflineos": {
            "telemetry_mode": "simulated_edge_planner", "claims_allowed": False,
            "execution_authorized": False, "target_identity_verified": False,
            "evidence_bundle_sha256": evidence_digests, "simulated_verdicts": simulated_verdicts,
        }},
    }
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid edge PlanBundle: {error}")
    prior_plans = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_plan = next((item for item in reversed(prior_plans) if item["contract_type"] == "PlanBundle"), None)
    if prior_plan is not None:
        return prior_plan["contract"]
    records = [(bundles[bundle_id], []) for bundle_id in sorted(refs)]
    records.extend([(mission, sorted(refs)), (plan, [mission["id"], *sorted(refs)])])
    try:
        append_platform_contracts(records, owner_tenant_id=principal.tenant_id,
                                  created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append edge platform contracts; no plan was returned") from exc
    return plan


def _compile_visual_contract_plan(mission: dict, evidence_bundles: list[dict], principal: Principal) -> dict:
    """Compile visual/video workload alternatives without rendering or authorizing execution."""
    workload = mission["workload"]
    profile = workload["profile"]
    required = {
        "profile_version", "model_id", "model_checkpoint_sha256", "input_assets_sha256",
        "task_evaluation_sha256", "task_evaluation_case_count", "target_device_id",
        "runtime_id", "runtime_version", "resolution", "dcae_factor", "video_frames",
        "model_params_b", "generation_paradigm", "denoise_steps", "target_vram_gb",
    }
    extra, missing = set(profile).difference(required), required.difference(profile)
    if extra:
        raise HTTPException(422, f"Visual workload profile has unsupported fields: {', '.join(sorted(extra))}")
    if missing:
        raise HTTPException(422, f"Visual workload profile is missing fields: {', '.join(sorted(missing))}")
    if profile["profile_version"] != "rooflineos.visual.v1":
        raise HTTPException(422, "Visual workload profile_version must be rooflineos.visual.v1")
    for key in ("model_id", "target_device_id", "runtime_id", "runtime_version"):
        value = profile[key]
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise HTTPException(422, f"Visual workload profile {key} must be a bounded declared label")
    for key in ("model_checkpoint_sha256", "input_assets_sha256", "task_evaluation_sha256"):
        if not isinstance(profile[key], str) or not re.fullmatch(r"[a-f0-9]{64}", profile[key]):
            raise HTTPException(422, f"Visual workload profile must pin {key}")
    count = profile["task_evaluation_case_count"]
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 10000:
        raise HTTPException(422, "Visual task_evaluation_case_count must be an integer from 1 through 10000")
    for key, minimum, maximum in (("resolution", 256, 4096), ("video_frames", 1, 128), ("denoise_steps", 4, 100)):
        value = profile[key]
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
            raise HTTPException(422, f"Visual profile {key} must be an integer from {minimum} through {maximum}")
    if isinstance(profile["dcae_factor"], bool) or not isinstance(profile["dcae_factor"], int) or profile["dcae_factor"] not in {8, 32, 64}:
        raise HTTPException(422, "Visual profile dcae_factor must be 8, 32, or 64")
    if not isinstance(profile["generation_paradigm"], str) or profile["generation_paradigm"] not in {"diffusion_dit", "var_hart"}:
        raise HTTPException(422, "Visual generation_paradigm must be diffusion_dit or var_hart")
    params = profile["model_params_b"]
    target_vram = profile["target_vram_gb"]
    if isinstance(params, bool) or not isinstance(params, (int, float)) or not 0.3 <= params <= 30:
        raise HTTPException(422, "Visual model_params_b must be between 0.3 and 30")
    if isinstance(target_vram, bool) or not isinstance(target_vram, (int, float)) or not 4 <= target_vram <= 192:
        raise HTTPException(422, "Visual target_vram_gb must be between 4 and 192")
    if not workload.get("task_evaluation_ref"):
        raise HTTPException(422, "Visual MissionSpec requires a task_evaluation_ref before planning")
    _required_task_quality_floor(mission)
    latency_matches = [item for item in mission["constraints"] if item["name"].strip().lower() == "latency_ms"]
    vram_matches = [item for item in mission["constraints"] if item["name"].strip().lower() == "vram_gb"]
    for name, matches, unit in (("latency_ms", latency_matches, "ms"), ("vram_gb", vram_matches, "gb")):
        if len(matches) != 1 or matches[0]["operator"] != "lte" or matches[0]["unit"].strip().lower() != unit:
            raise HTTPException(422, f"Visual MissionSpec must declare one lte {name} constraint in {unit} units")
        value = matches[0]["value"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise HTTPException(422, f"Visual MissionSpec {name} limit must be positive")
    latency_limit = float(latency_matches[0]["value"])
    vram_limit = min(float(target_vram), float(vram_matches[0]["value"]))

    refs = set(mission["evidence_bundle_refs"])
    bundles = {bundle["id"]: bundle for bundle in evidence_bundles}
    if not refs or refs != refs.intersection(bundles):
        raise HTTPException(422, "Every visual MissionSpec evidence_bundle_ref must resolve to a supplied EvidenceBundle")
    source_hashes = {
        source.get("sha256")
        for bundle_id in refs for source in bundles[bundle_id].get("sources", [])
        if isinstance(source, dict)
    }
    required_hashes = {profile["model_checkpoint_sha256"], profile["input_assets_sha256"], profile["task_evaluation_sha256"]}
    if not required_hashes.issubset(source_hashes):
        raise HTTPException(422, "Visual checkpoint, input assets, and task suite hashes must resolve to pinned EvidenceBundle sources")

    mission_bytes = json.dumps(mission, sort_keys=True, separators=(",", ":")).encode()
    mission_sha256 = hashlib.sha256(mission_bytes).hexdigest()
    evidence_digests = {
        bundle_id: hashlib.sha256(json.dumps(bundles[bundle_id], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        for bundle_id in sorted(refs)
    }
    plan_seed = json.dumps({
        "mission_sha256": mission_sha256, "evidence_bundle_sha256": evidence_digests,
        "compiler": producer_revision(), "visual_profile": profile,
    }, sort_keys=True, separators=(",", ":")).encode()
    plan_id = "plan:" + hashlib.sha256(plan_seed).hexdigest()[:32]
    candidates = []
    simulated_verdicts = {}
    for attention_mode in ("softmax", "sana_linear"):
        for quantized in (False, True):
            result = plan_visual_generation(
                resolution=profile["resolution"], dcae_factor=profile["dcae_factor"],
                attention_mode=attention_mode, video_frames=profile["video_frames"],
                model_params_b=float(params), enable_svdquant_w4a4=quantized,
                generation_paradigm=profile["generation_paradigm"],
                denoise_steps=profile["denoise_steps"], target_vram_gb=vram_limit,
            )
            key = f"{attention_mode}-quantized-{int(quantized)}"
            candidate_id = "candidate-visual-" + hashlib.sha256(key.encode()).hexdigest()[:16]
            feasible = bool(result["fits_target_vram"] and result["optimized_latency_ms"] <= latency_limit)
            verdict = "SIMULATED_BUDGET_FIT" if feasible else "SIMULATED_BUDGET_OVER_LIMIT"
            simulated_verdicts[candidate_id] = verdict
            candidates.append({
                "candidate_id": candidate_id,
                "components": [{
                    "kind": "simulated_visual_plan", "model_id": profile["model_id"],
                    "target_device_id": profile["target_device_id"], "target_identity_verified": False,
                    "runtime_id": profile["runtime_id"], "runtime_version": profile["runtime_version"],
                    "model_checkpoint_sha256": profile["model_checkpoint_sha256"],
                    "input_assets_sha256": profile["input_assets_sha256"],
                    "task_evaluation_ref": workload["task_evaluation_ref"],
                    "attention_mode": attention_mode, "svdquant_w4a4": quantized,
                    "simulated_feasible": feasible, "simulated_planner_verdict": verdict,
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
    plan = {
        "contract_type": "PlanBundle", "contract_version": "1.0.0", "id": plan_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": mission["id"], "mission_sha256": mission_sha256,
        "candidates": candidates, "selected_candidate_id": None, "approval_required": True,
        "extensions": {"rooflineos": {
            "telemetry_mode": "simulated_visual_planner", "claims_allowed": False,
            "execution_authorized": False, "target_identity_verified": False,
            "evidence_bundle_sha256": evidence_digests, "simulated_verdicts": simulated_verdicts,
        }},
    }
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid visual PlanBundle: {error}")
    prior_plans = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_plan = next((item for item in reversed(prior_plans) if item["contract_type"] == "PlanBundle"), None)
    if prior_plan is not None:
        return prior_plan["contract"]
    records = [(bundles[bundle_id], []) for bundle_id in sorted(refs)]
    records.extend([(mission, sorted(refs)), (plan, [mission["id"], *sorted(refs)])])
    try:
        append_platform_contracts(records, owner_tenant_id=principal.tenant_id,
                                  created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append visual platform contracts; no plan was returned") from exc
    return plan


def _compile_training_contract_plan(mission: dict, evidence_bundles: list[dict], principal: Principal) -> dict:
    """Compile cluster or adaptation alternatives as simulation-only contracts."""
    workload = mission["workload"]
    profile = workload["profile"]
    common = {
        "profile_version", "model_id", "model_checkpoint_sha256", "dataset_split_sha256",
        "task_evaluation_sha256", "task_evaluation_case_count", "cluster_id", "framework_id",
        "framework_version", "mode", "model_params_b", "gpu_hbm_gb",
    }
    mode = profile.get("mode")
    if not isinstance(mode, str) or mode not in {"pretrain", "posttrain"}:
        raise HTTPException(422, "Training profile mode must be pretrain or posttrain")
    required = common | ({"num_gpus", "gpus_per_node", "intra_node_bw_gbps", "inter_node_bw_gbps", "microbatches"} if mode == "pretrain" else set())
    extra, missing = set(profile).difference(required), required.difference(profile)
    if extra:
        raise HTTPException(422, f"Training workload profile has unsupported fields: {', '.join(sorted(extra))}")
    if missing:
        raise HTTPException(422, f"Training workload profile is missing fields: {', '.join(sorted(missing))}")
    if profile["profile_version"] != "rooflineos.training.v1":
        raise HTTPException(422, "Training workload profile_version must be rooflineos.training.v1")
    for key in ("model_id", "cluster_id", "framework_id", "framework_version"):
        value = profile[key]
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise HTTPException(422, f"Training workload profile {key} must be a bounded declared label")
    for key in ("model_checkpoint_sha256", "dataset_split_sha256", "task_evaluation_sha256"):
        if not isinstance(profile[key], str) or not re.fullmatch(r"[a-f0-9]{64}", profile[key]):
            raise HTTPException(422, f"Training workload profile must pin {key}")
    count = profile["task_evaluation_case_count"]
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 10000:
        raise HTTPException(422, "Training task_evaluation_case_count must be an integer from 1 through 10000")
    params = profile["model_params_b"]
    hbm = profile["gpu_hbm_gb"]
    if isinstance(params, bool) or not isinstance(params, (int, float)) or not 1 <= params <= 1000:
        raise HTTPException(422, "Training model_params_b must be between 1 and 1000")
    if isinstance(hbm, bool) or not isinstance(hbm, (int, float)) or not 16 <= hbm <= 256:
        raise HTTPException(422, "Training gpu_hbm_gb must be between 16 and 256")
    if not workload.get("task_evaluation_ref"):
        raise HTTPException(422, "Training MissionSpec requires a task_evaluation_ref before planning")
    _required_task_quality_floor(mission)
    limit_name = "hbm_per_gpu_gb" if mode == "pretrain" else "memory_gb"
    limit_matches = [item for item in mission["constraints"] if item["name"].strip().lower() == limit_name]
    if len(limit_matches) != 1 or limit_matches[0]["operator"] != "lte" or limit_matches[0]["unit"].strip().lower() != "gb":
        raise HTTPException(422, f"Training MissionSpec must declare one lte {limit_name} constraint in GB units")
    limit_value = limit_matches[0]["value"]
    if isinstance(limit_value, bool) or not isinstance(limit_value, (int, float)) or limit_value <= 0:
        raise HTTPException(422, f"Training MissionSpec {limit_name} limit must be positive")
    memory_limit = min(float(hbm), float(limit_value))
    if mode == "pretrain":
        bounds = {
            "num_gpus": (1, 2048), "gpus_per_node": (1, 16), "microbatches": (4, 256),
        }
        for key, (minimum, maximum) in bounds.items():
            value = profile[key]
            if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
                raise HTTPException(422, f"Training {key} must be an integer from {minimum} through {maximum}")
        for key, minimum, maximum in (("intra_node_bw_gbps", 50, 3600), ("inter_node_bw_gbps", 10, 800)):
            value = profile[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= maximum:
                raise HTTPException(422, f"Training {key} must be between {minimum} and {maximum}")

    refs = set(mission["evidence_bundle_refs"])
    bundles = {bundle["id"]: bundle for bundle in evidence_bundles}
    if not refs or refs != refs.intersection(bundles):
        raise HTTPException(422, "Every training MissionSpec evidence_bundle_ref must resolve to a supplied EvidenceBundle")
    source_hashes = {
        source.get("sha256")
        for bundle_id in refs for source in bundles[bundle_id].get("sources", [])
        if isinstance(source, dict)
    }
    required_hashes = {
        profile["model_checkpoint_sha256"], profile["dataset_split_sha256"], profile["task_evaluation_sha256"],
    }
    if not required_hashes.issubset(source_hashes):
        raise HTTPException(422, "Training checkpoint, dataset split, and task suite hashes must resolve to pinned EvidenceBundle sources")

    mission_bytes = json.dumps(mission, sort_keys=True, separators=(",", ":")).encode()
    mission_sha256 = hashlib.sha256(mission_bytes).hexdigest()
    evidence_digests = {
        bundle_id: hashlib.sha256(json.dumps(bundles[bundle_id], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        for bundle_id in sorted(refs)
    }
    plan_seed = json.dumps({
        "mission_sha256": mission_sha256, "evidence_bundle_sha256": evidence_digests,
        "compiler": producer_revision(), "training_profile": profile,
    }, sort_keys=True, separators=(",", ":")).encode()
    plan_id = "plan:" + hashlib.sha256(plan_seed).hexdigest()[:32]
    candidates = []
    simulated_verdicts = {}
    if mode == "pretrain":
        variants = []
        for precision in ("block_fp8", "nvfp4", "bf16"):
            result = plan_cluster(
                mode=mode, model_params_b=float(params), num_gpus=profile["num_gpus"],
                gpus_per_node=profile["gpus_per_node"], gpu_hbm_gb=memory_limit,
                intra_node_bw_gbps=float(profile["intra_node_bw_gbps"]),
                inter_node_bw_gbps=float(profile["inter_node_bw_gbps"]),
                microbatches=profile["microbatches"], precision=precision,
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
                "kind": "simulated_training_plan", "mode": mode, "method": method,
                "model_id": profile["model_id"], "cluster_id": profile["cluster_id"],
                "cluster_identity_verified": False, "framework_id": profile["framework_id"],
                "framework_version": profile["framework_version"],
                "model_checkpoint_sha256": profile["model_checkpoint_sha256"],
                "dataset_split_sha256": profile["dataset_split_sha256"],
                "task_evaluation_ref": workload["task_evaluation_ref"],
                "simulated_feasible": feasible, "simulated_planner_verdict": verdict,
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
    plan = {
        "contract_type": "PlanBundle", "contract_version": "1.0.0", "id": plan_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": mission["id"], "mission_sha256": mission_sha256,
        "candidates": candidates, "selected_candidate_id": None, "approval_required": True,
        "extensions": {"rooflineos": {
            "telemetry_mode": "simulated_training_planner", "claims_allowed": False,
            "execution_authorized": False, "target_identity_verified": False,
            "evidence_bundle_sha256": evidence_digests, "simulated_verdicts": simulated_verdicts,
        }},
    }
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid training PlanBundle: {error}")
    prior_plans = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_plan = next((item for item in reversed(prior_plans) if item["contract_type"] == "PlanBundle"), None)
    if prior_plan is not None:
        return prior_plan["contract"]
    records = [(bundles[bundle_id], []) for bundle_id in sorted(refs)]
    records.extend([(mission, sorted(refs)), (plan, [mission["id"], *sorted(refs)])])
    try:
        append_platform_contracts(records, owner_tenant_id=principal.tenant_id,
                                  created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append training platform contracts; no plan was returned") from exc
    return plan


def _compile_session_csrf_token(session_token: str) -> str:
    secret = os.environ.get("ROOFLINEOS_COMPILE_CSRF_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        raise HTTPException(503, "RooflineOS compile-session CSRF protection is not configured")
    return hmac.new(secret.encode("utf-8"), session_token.encode("utf-8"), hashlib.sha256).hexdigest()


def _require_compile_session_csrf(request: Request, session_token: str, csrf_token: str | None) -> None:
    expected_origin = os.environ.get("ROOFLINEOS_SESSION_ORIGIN", "").rstrip("/")
    parsed_origin = urlsplit(expected_origin)
    local_profile = os.environ.get("PLATFORM_ENVIRONMENT", "production").casefold() in {"local", "test"}
    if (
        not expected_origin or parsed_origin.scheme not in ({"https", "http"} if local_profile else {"https"})
        or not parsed_origin.netloc or parsed_origin.username or parsed_origin.password
        or parsed_origin.path or parsed_origin.query or parsed_origin.fragment
    ):
        raise HTTPException(503, "RooflineOS browser-session origin is not configured")
    if request.headers.get("origin") != expected_origin:
        raise HTTPException(403, "RooflineOS browser-session requests must use the configured same origin")
    expected_token = _compile_session_csrf_token(session_token)
    if not csrf_token or not hmac.compare_digest(csrf_token, expected_token):
        raise HTTPException(403, "A valid RooflineOS compile-session CSRF token is required")


@router.get("/session/csrf")
def compile_session_csrf(
    session_token: str | None = Cookie(default=None, alias="rooflineos_compile_session"),
) -> Response:
    """Return an origin-bound CSRF token for the upstream-issued compile session."""
    if not session_token:
        raise HTTPException(401, "A signed RooflineOS compile session is required")
    require_principal(f"Bearer {session_token}", "mission:compile", required_role="operator", allow_production=True)
    return Response(
        content=json.dumps({"csrf_token": _compile_session_csrf_token(session_token)}),
        media_type="application/json",
        headers={"Cache-Control": "no-store", "Cross-Origin-Resource-Policy": "same-origin", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/compile-contract")
def compile_contract_mission(
    body: ContractMissionRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    session_token: str | None = Cookie(default=None, alias="rooflineos_compile_session"),
) -> dict:
    """Compile a versioned serving mission into a simulated, non-executing PlanBundle."""
    if authorization:
        credential = authorization
    elif session_token:
        _require_compile_session_csrf(request, session_token, csrf_token)
        credential = f"Bearer {session_token}"
    else:
        credential = None
    # This route only appends a simulated PlanBundle with no selected candidate and
    # approval_required=true. It cannot execute or authorize deployment.
    principal = require_principal(credential, "mission:compile", required_role="operator", allow_production=True)
    mission = body.mission_spec
    error = contract_validation_error(mission)
    if error:
        raise HTTPException(422, f"Invalid MissionSpec: {error}")
    for bundle in body.evidence_bundles:
        error = contract_validation_error(bundle)
        if error:
            raise HTTPException(422, f"Invalid EvidenceBundle: {error}")

    if mission.get("risk_class", "analysis") not in {"analysis", "sandbox_experiment"}:
        raise HTTPException(422, "This compiler only emits non-executing analysis or sandbox plans")
    refs = set(mission["evidence_bundle_refs"])
    bundles = {bundle["id"]: bundle for bundle in body.evidence_bundles}
    if refs != refs.intersection(bundles):
        raise HTTPException(422, "Every MissionSpec evidence_bundle_ref must resolve to a supplied EvidenceBundle")
    if not refs:
        raise HTTPException(422, "MissionSpec must reference at least one EvidenceBundle")
    if mission.get("risk_class") == "sandbox_experiment" and not any(
        claim["claims_allowed"] for bundle in body.evidence_bundles if bundle["id"] in refs for claim in bundle["claims"]
    ):
        raise HTTPException(422, "Sandbox plans require at least one human-reviewed evidence claim")

    if mission["workload"]["family"] == "precision":
        return _compile_precision_contract_plan(mission, body.evidence_bundles, principal)
    if mission["workload"]["family"] == "edge_robotics":
        return _compile_edge_contract_plan(mission, body.evidence_bundles, principal)
    if mission["workload"]["family"] == "visual_video":
        return _compile_visual_contract_plan(mission, body.evidence_bundles, principal)
    if mission["workload"]["family"] == "training_adaptation":
        return _compile_training_contract_plan(mission, body.evidence_bundles, principal)
    if mission["workload"]["family"] != "serving":
        raise HTTPException(422, "This contract compiler currently supports serving, precision, edge_robotics, visual_video, and training_adaptation mission families only")
    if not mission["workload"].get("task_evaluation_ref"):
        raise HTTPException(422, "Serving MissionSpec requires a task_evaluation_ref before planning")
    _required_task_quality_floor(mission)

    workload = mission["workload"]
    profile = workload["profile"]
    if profile.get("profile_version") != "rooflineos.serving.v1":
        raise HTTPException(422, "Serving workload profile_version must be rooflineos.serving.v1")
    if not isinstance(profile.get("task_evaluation_sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", profile["task_evaluation_sha256"]):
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
    try:
        compile_request = MissionCompileRequest(
            name=mission["title"],
            modality="llm",
            model_params_b=profile["model_params_b"],
            hardware_id=profile["hardware_id"],
            num_devices=profile["num_devices"],
            slo_ttft_ms=_required_slo(mission, {"ttft_ms", "time_to_first_token_ms"}),
            slo_tpot_ms=_required_slo(mission, {"tpot_ms", "time_per_output_token_ms"}),
            outlier_magnitude_x=profile.get("outlier_magnitude_x", 50.0),
            target_bits=profile.get("target_bits", 4),
            context_tokens=profile.get("context_tokens", 131072),
        )
    except PydanticValidationError as exc:
        raise HTTPException(422, f"Invalid serving workload profile: {exc}") from exc

    params = compile_request.model_dump()
    compared = compare_hardware_for_mission(**{key: value for key, value in params.items() if key != "hardware_id"})
    mission_bytes = json.dumps(mission, sort_keys=True, separators=(",", ":")).encode()
    evidence_digests = {
        bundle_id: hashlib.sha256(json.dumps(bundles[bundle_id], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        for bundle_id in sorted(refs)
    }
    plan_seed = json.dumps(
        {"mission_sha256": hashlib.sha256(mission_bytes).hexdigest(), "evidence_bundle_sha256": evidence_digests, "compiler": producer_revision()},
        sort_keys=True, separators=(",", ":"),
    ).encode()
    plan_id = "plan:" + hashlib.sha256(plan_seed).hexdigest()[:32]
    candidates = []
    simulated_verdicts = {}
    for row in compared["candidates"]:
        candidate_id = f"candidate-{row['hardware_id']}"
        simulated_verdicts[candidate_id] = row["verdict"]
        candidates.append({
            "candidate_id": candidate_id,
            "components": [{
                "kind": "simulated_serving_plan", "hardware_id": row["hardware_id"],
                "hardware_name": row["hardware_name"],
                "task_evaluation_ref": mission["workload"]["task_evaluation_ref"],
                "simulated_feasible": row["verdict"] == "SIMULATED_FEASIBLE",
                "simulated_planner_verdict": row["verdict"],
                "hysteresis": row["hysteresis"], "kill_criterion": row["kill_criterion"],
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
    plan = {
        "contract_type": "PlanBundle", "contract_version": "1.0.0", "id": plan_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": mission["id"], "mission_sha256": hashlib.sha256(mission_bytes).hexdigest(),
        "candidates": candidates, "selected_candidate_id": None, "approval_required": True,
        "extensions": {"rooflineos": {"telemetry_mode": "simulated_physics_kernel", "claims_allowed": False, "evidence_bundle_sha256": evidence_digests, "simulated_verdicts": simulated_verdicts}},
    }
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid PlanBundle: {error}")
    prior_plans = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_plan = next((item for item in reversed(prior_plans) if item["contract_type"] == "PlanBundle"), None)
    if prior_plan is not None:
        return prior_plan["contract"]
    records = [
        (bundle, []) for bundle in body.evidence_bundles if bundle["id"] in refs
    ]
    records.extend([
        (mission, sorted(refs)),
        (plan, [mission["id"], *sorted(refs)]),
    ])
    try:
        append_platform_contracts(records, owner_tenant_id=principal.tenant_id,
                                  created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append platform contracts; no plan was returned") from exc
    return plan


def _append_task_evaluation(
    plan_id: str,
    body: TaskEvaluationImportRequest,
    principal: Principal,
    *,
    runtime_timing_measured: bool,
) -> dict:
    """Append a task report with declared origin and a non-authorizing hold receipt."""
    import_started = time.monotonic()
    if len(body.model_dump_json().encode("utf-8")) > 1_000_000:
        raise HTTPException(413, "Task evaluation report exceeds the 1 MB import limit")
    plan_records = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    plan_record = next((item for item in reversed(plan_records) if item["contract_type"] == "PlanBundle"), None)
    if plan_record is None:
        raise HTTPException(404, "Unknown PlanBundle")
    plan = plan_record["contract"]
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(409, f"Stored PlanBundle is invalid: {error}")
    candidate = next((item for item in plan["candidates"] if item["candidate_id"] == body.candidate_id), None)
    if candidate is None:
        raise HTTPException(422, "candidate_id is not present in the PlanBundle")
    mission_records = platform_contract_records(plan["mission_ref"], owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    mission_record = next((item for item in reversed(mission_records) if item["contract_type"] == "MissionSpec"), None)
    if mission_record is None:
        raise HTTPException(409, "PlanBundle MissionSpec is unavailable")
    mission = mission_record["contract"]
    expected_suite = mission["workload"].get("task_evaluation_ref")
    if body.task_evaluation_ref != expected_suite:
        raise HTTPException(422, "task_evaluation_ref does not match the MissionSpec")
    if body.suite_sha256 != mission["workload"]["profile"].get("task_evaluation_sha256"):
        raise HTTPException(422, "suite_sha256 does not match the MissionSpec-pinned evaluation suite")
    quality_floor = _required_task_quality_floor(mission)
    case_ids = [item.case_id for item in body.results]
    if len(set(case_ids)) != len(case_ids):
        raise HTTPException(422, "Task evaluation results must have unique case_id values")
    expected_case_count = mission["workload"]["profile"].get("task_evaluation_case_count")
    if len(body.results) != expected_case_count:
        raise HTTPException(422, "Task evaluation report case count does not match the MissionSpec")

    report_origin = "rooflineos_task_evaluator" if runtime_timing_measured else "operator_import"
    report = body.model_dump(exclude={"idempotency_key"}, exclude_none=True)
    report["report_origin"] = report_origin
    report["report_origin_verified"] = False
    durations = [float(item.duration_ms) for item in body.results if item.duration_ms is not None]
    latency_evidence_class = "measured" if runtime_timing_measured else "operator_supplied"
    latency_scope = (
        "Evaluator-host wall clock from immediately before each HTTP POST until the complete response body is parsed; includes network transit, server queue/compute time, response transit, and JSON parse; excludes suite scheduling and target-internal TTFT/TPOT."
    )
    latency_summary = {
        "metric": "evaluator_client_round_trip_p95",
        "unit": "ms",
        "p50_ms": _linear_percentile(durations, 0.50),
        "p95_ms": _linear_percentile(durations, 0.95),
        "sample_count": len(durations),
        "case_count": len(body.results),
        "evidence_class": latency_evidence_class if durations else "unavailable",
        "scope": latency_scope,
    }
    report["latency_summary"] = latency_summary
    report_bytes = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    report_sha256 = hashlib.sha256(report_bytes).hexdigest()
    idempotency_digest = hashlib.sha256(body.idempotency_key.encode("utf-8")).hexdigest()
    run_token = hashlib.sha256(f"{principal.tenant_id}:{principal.subject}:{plan_id}:{body.idempotency_key}".encode("utf-8")).hexdigest()[:32]
    run_id = f"task-eval-run:{plan_id}:{run_token}"
    decision_id = f"task-eval-decision:{plan_id}:{run_token}"
    prior_run = platform_contract_records(run_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_receipt = platform_contract_records(decision_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    if prior_run or prior_receipt:
        run_record = next((item for item in reversed(prior_run) if item["contract_type"] == "ExperimentRun"), None)
        receipt_record = next((item for item in reversed(prior_receipt) if item["contract_type"] == "DecisionReceipt"), None)
        if run_record is None or receipt_record is None:
            raise HTTPException(409, "Idempotent task-evaluation records are incomplete; inspect the durable ledger")
        existing = run_record["contract"]
        ext = existing.get("extensions", {}).get("rooflineos", {})
        if ext.get("idempotency_key_sha256") != idempotency_digest or ext.get("candidate_id") != body.candidate_id:
            raise HTTPException(409, "idempotency_key was already used with a different candidate")
        auth = ext.get("operator_authentication", {})
        if auth.get("subject") != principal.subject or auth.get("tenant_id") != principal.tenant_id:
            raise HTTPException(409, "idempotency_key belongs to a different signed principal")
        if not existing.get("artifacts") or existing["artifacts"][0].get("sha256") != report_sha256:
            raise HTTPException(409, "idempotency_key was already used with a different task report")
        return {"experiment_run": existing, "decision_receipt": receipt_record["contract"], "claims_allowed": False}

    try:
        report_attestation = sign_report_attestation(
            report_sha256=report_sha256, mission_ref=plan["mission_ref"], plan_ref=plan_id,
            run_ref=run_id, candidate_id=body.candidate_id, report_origin=report_origin,
        )
    except ReportAttestationConfigurationError as exc:
        raise HTTPException(503, "RooflineOS report signing is configured incorrectly; no report was recorded") from exc

    score = sum(item.passed for item in body.results) / len(body.results)
    quality_passed = score >= quality_floor and all(item.error is None for item in body.results)
    started = datetime.now(timezone.utc)
    artifact_id = f"task-eval-report:{run_token}"
    run = {
        "contract_type": "ExperimentRun", "contract_version": "1.0.0", "id": run_id,
        "created_at": started.isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": plan["mission_ref"], "plan_ref": plan_id,
        "status": "passed" if quality_passed else "failed",
        "environment": {"mode": "external_observation", "host": {"target_id": body.target_id}},
        "budgets": {"wall_time_seconds": max((body.evaluation_wall_time_seconds or 0) + time.monotonic() - import_started, 0.000001), "tokens": None, "tool_calls": len(body.results) if body.model_id else 0, "cost_usd": None},
        "verifiers": [
            {"name": "task_suite_matches_mission", "status": "passed", "result_ref": body.task_evaluation_ref},
            {"name": "task_quality_floor", "status": "passed" if quality_passed else "failed", "result_ref": None},
        ],
        "artifacts": [{"artifact_id": artifact_id, "sha256": report_sha256, "media_type": "application/json"}],
        "observations": [{
            "metric": "task_quality", "unit": "ratio", "availability": "available", "value": score,
            "evidence_class": "operator_supplied", "evidence_refs": [artifact_id], "unavailable_reason": None,
        }, ({
            "metric": "evaluator_client_round_trip_p95", "unit": "ms", "availability": "available",
            "value": latency_summary["p95_ms"], "evidence_class": latency_summary["evidence_class"],
            "evidence_refs": [artifact_id], "unavailable_reason": None,
        } if durations else {
            "metric": "evaluator_client_round_trip_p95", "unit": "ms", "availability": "unavailable",
            "value": None, "evidence_class": "unavailable", "evidence_refs": [],
            "unavailable_reason": "No per-case client wall-clock durations were supplied.",
        })],
        "attempt": 1,
        "extensions": {"rooflineos": {
            "candidate_id": body.candidate_id, "task_evaluation_ref": body.task_evaluation_ref,
            "suite_sha256": body.suite_sha256, "evaluator_revision": body.evaluator_revision,
            "operator_supplied_report": report_origin == "operator_import",
            "report_origin": report_origin, "report_origin_verified": False,
            **({"report_attestation": report_attestation} if report_attestation else {}),
            "target_identity_verified": False,
            "operator_authentication": {
                "mechanism": "jwt_rs256", "credential_validated": True,
                "issuer": principal.issuer, "audience": principal.audience,
                "subject": principal.subject, "tenant_id": principal.tenant_id,
                "roles": list(principal.roles), "scopes": list(principal.scopes),
                "signed_subject_claim_verified": True, "individual_identity_verified": False,
                "tenant_isolation_enforced": False,
            },
            "quality_floor": quality_floor, "case_count": len(body.results),
            "runtime_timing_measured": runtime_timing_measured,
            "latency_summary": latency_summary,
            "idempotency_key_sha256": idempotency_digest,
            "telemetry_mode": "allowlisted_openai_compatible_task_run" if runtime_timing_measured else "operator_supplied_task_report",
            "wall_time_scope": "bounded_runtime_evaluation_plus_report_validation" if body.model_id else "report_validation_and_record_construction_only",
            "operator_report": report,
        }},
    }
    runtime_metadata = {key: value for key, value in {
        "model_id": body.model_id,
        "target_origin": body.target_origin,
        "target_identity_verified": False if body.model_id else None,
        "transcript_sha256": body.transcript_sha256,
        "telemetry_mode": body.telemetry_mode,
        "task_score": score if body.model_id else None,
    }.items() if value is not None}
    if runtime_metadata:
        run["extensions"]["rooflineos"].update(runtime_metadata)
    error = contract_validation_error(run)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid task-evaluation ExperimentRun: {error}")
    receipt = {
        "contract_type": "DecisionReceipt", "contract_version": "1.0.0", "id": decision_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": plan["mission_ref"], "plan_ref": plan_id, "run_refs": [run_id],
        "decision": "hold", "rationale": "The signed operator identity does not authenticate the evaluator runtime or target model; require human review and supported target telemetry.",
        "gate_status": "human_review_required", "approvals": [], "claims_allowed": False,
        "extensions": {"rooflineos": {"execution_authorized": False, "task_report_sha256": report_sha256}},
    }
    error = contract_validation_error(receipt)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid task-evaluation DecisionReceipt: {error}")
    try:
        append_platform_contracts([
            (run, [plan["mission_ref"], plan_id]),
            (receipt, [plan["mission_ref"], plan_id, run_id]),
        ], owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append task-evaluation ExperimentRun and DecisionReceipt") from exc
    return {"experiment_run": run, "decision_receipt": receipt, "claims_allowed": False}


@router.post("/contracts/{plan_id}/import-task-evaluation")
def import_task_evaluation(
    plan_id: str,
    body: TaskEvaluationImportRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    """Append an operator-supplied task report and a non-authorizing hold receipt."""
    principal = require_principal(authorization, "task-eval:run", required_role="operator")
    return _append_task_evaluation(plan_id, body, principal, runtime_timing_measured=False)


@router.post("/contracts/{plan_id}/run-task-evaluation")
async def run_task_evaluation(
    plan_id: str,
    body: TaskEvaluationRunRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    """Execute a mission-pinned task suite on an allowlisted OpenAI-compatible runtime."""
    principal = require_principal(authorization, "task-eval:run", required_role="operator")
    if len(body.model_dump_json().encode("utf-8")) > 1_050_000:
        raise HTTPException(413, "Task evaluation request exceeds the 1.05 MB execution limit")
    plan_records = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    plan_record = next((item for item in reversed(plan_records) if item["contract_type"] == "PlanBundle"), None)
    if plan_record is None:
        raise HTTPException(404, "Unknown PlanBundle")
    plan = plan_record["contract"]
    candidate = next((item for item in plan["candidates"] if item["candidate_id"] == body.candidate_id), None)
    if candidate is None:
        raise HTTPException(422, "candidate_id is not present in the PlanBundle")
    mission_records = platform_contract_records(plan["mission_ref"], owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    mission_record = next((item for item in reversed(mission_records) if item["contract_type"] == "MissionSpec"), None)
    if mission_record is None:
        raise HTTPException(409, "PlanBundle MissionSpec is unavailable")
    mission = mission_record["contract"]
    workload = mission["workload"]
    profile = workload["profile"]
    try:
        validate_suite(
            body.suite,
            expected_ref=workload["task_evaluation_ref"],
            expected_sha256=profile["task_evaluation_sha256"],
            expected_case_count=profile["task_evaluation_case_count"],
        )
        target = normalize_target(body.target_url)
        validate_task_evaluation_target(target)
    except (TaskEvaluationError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc

    run_token = hashlib.sha256(f"{principal.tenant_id}:{principal.subject}:{plan_id}:{body.idempotency_key}".encode("utf-8")).hexdigest()[:32]
    prior_run_id = f"task-eval-run:{plan_id}:{run_token}"
    prior_receipt_id = f"task-eval-decision:{plan_id}:{run_token}"
    prior_runs = platform_contract_records(prior_run_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_receipts = platform_contract_records(prior_receipt_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    if prior_runs or prior_receipts:
        run_record = next((item for item in reversed(prior_runs) if item["contract_type"] == "ExperimentRun"), None)
        receipt_record = next((item for item in reversed(prior_receipts) if item["contract_type"] == "DecisionReceipt"), None)
        if run_record is None or receipt_record is None:
            raise HTTPException(409, "Idempotent task-evaluation records are incomplete; inspect the durable ledger")
        existing = run_record["contract"]
        extension = existing.get("extensions", {}).get("rooflineos", {})
        source_report = extension.get("operator_report", {})
        expected_key_hash = hashlib.sha256(body.idempotency_key.encode("utf-8")).hexdigest()
        if (extension.get("idempotency_key_sha256") != expected_key_hash
                or extension.get("candidate_id") != body.candidate_id
                or extension.get("operator_authentication", {}).get("subject") != principal.subject
                or extension.get("operator_authentication", {}).get("tenant_id") != principal.tenant_id
                or source_report.get("suite_sha256") != profile["task_evaluation_sha256"]
                or source_report.get("model_id") != body.model_id
                or source_report.get("target_origin") != target
                or source_report.get("target_id") != body.target_id):
            raise HTTPException(409, "idempotency_key was already used with a different task evaluation request")
        return {"experiment_run": existing, "decision_receipt": receipt_record["contract"], "claims_allowed": False,
                "execution": {"telemetry_mode": extension.get("telemetry_mode"), "target_identity_verified": False,
                              "score": extension.get("task_score"),
                              "transcript_sha256": extension.get("transcript_sha256"),
                              "latency_summary": extension.get("latency_summary"), "claims_allowed": False}}

    api_key = os.environ.get("ROOFLINE_TASK_EVALUATION_API_KEY")
    try:
        report = await execute_task_suite(
            suite=body.suite,
            expected_ref=workload["task_evaluation_ref"],
            expected_sha256=profile["task_evaluation_sha256"],
            expected_case_count=profile["task_evaluation_case_count"],
            target_url=target,
            target_id=body.target_id,
            model_id=body.model_id,
            evaluator_revision=producer_revision(),
            run_ref=prior_run_id,
            api_key=api_key,
        )
    except TaskEvaluationError as exc:
        raise HTTPException(422, str(exc)) from exc
    imported = TaskEvaluationImportRequest(
        candidate_id=body.candidate_id,
        idempotency_key=body.idempotency_key,
        task_evaluation_ref=report["task_evaluation_ref"],
        suite_sha256=report["suite_sha256"],
        target_id=report["target_id"],
        evaluator_revision=report["evaluator_revision"],
        results=report["results"],
        model_id=report["model_id"],
        target_origin=report["target_origin"],
        target_challenge=report["target_challenge"],
        transcript_sha256=report["transcript_sha256"],
        telemetry_mode=report["telemetry_mode"],
        evaluation_wall_time_seconds=report["wall_time_seconds"],
    )
    result = _append_task_evaluation(plan_id, imported, principal, runtime_timing_measured=True)
    result["execution"] = {
        "telemetry_mode": report["telemetry_mode"],
        "target_identity_verified": False,
        "score": report["score"],
        "transcript_sha256": report["transcript_sha256"],
        "latency_summary": result["experiment_run"]["extensions"]["rooflineos"]["latency_summary"],
        "claims_allowed": False,
    }
    return result


@router.get("/contracts/{plan_id}/export-review-bundle")
def export_contract_review_bundle(
    plan_id: str,
    authorization: str | None = Header(default=None),
    session_token: str | None = Cookie(default=None, alias="rooflineos_read_session"),
) -> Response:
    """Export a tenant-owned, hash-checked, deterministic archive of persisted review contracts."""
    credential = authorization or (f"Bearer {session_token}" if session_token else None)
    principal = require_principal(
        credential, "mission:read", required_role="operator", allow_production=True,
    )
    try:
        plan_records = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
        plan_record = next((row for row in reversed(plan_records) if row["contract_type"] == "PlanBundle"), None)
        if plan_record is None:
            raise HTTPException(404, "Unknown PlanBundle")
        plan = plan_record["contract"]
        mission_records = platform_contract_records(plan.get("mission_ref", ""), owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
        mission_record = next((row for row in reversed(mission_records) if row["contract_type"] == "MissionSpec"), None)
        if mission_record is None:
            raise HTTPException(409, "Persisted PlanBundle is missing its MissionSpec")
        mission = mission_record["contract"]
        evidence_refs = sorted(set(mission.get("evidence_bundle_refs", [])))
        evidence_bundles = []
        for evidence_id in evidence_refs:
            records = platform_contract_records(evidence_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
            evidence_record = next((row for row in reversed(records) if row["contract_type"] == "EvidenceBundle"), None)
            if evidence_record is None:
                raise HTTPException(409, f"Persisted MissionSpec is missing EvidenceBundle {evidence_id}")
            evidence_bundles.append(evidence_record["contract"])

        canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if (plan.get("id") != plan_id
                or plan.get("mission_sha256") != hashlib.sha256(canonical(mission)).hexdigest()
                or mission.get("id") != plan.get("mission_ref")
                or not {mission.get("id"), *evidence_refs}.issubset(set(plan_record["parent_ids"]))
                or not set(evidence_refs).issubset(set(mission_record["parent_ids"]))
                or mission.get("risk_class", "analysis") not in {"analysis", "sandbox_experiment"}):
            raise HTTPException(409, "Persisted contract lineage does not match the PlanBundle")
        evidence_hashes = plan.get("extensions", {}).get("rooflineos", {}).get("evidence_bundle_sha256", {})
        if set(evidence_hashes) != set(evidence_refs):
            raise HTTPException(409, "Persisted PlanBundle evidence reference set does not match MissionSpec")
        for evidence in evidence_bundles:
            if evidence_hashes.get(evidence["id"]) != hashlib.sha256(canonical(evidence)).hexdigest():
                raise HTTPException(409, f"Persisted EvidenceBundle digest does not match PlanBundle: {evidence['id']}")
        for contract in [mission, plan, *evidence_bundles]:
            error = contract_validation_error(contract)
            if error:
                raise HTTPException(409, f"Persisted review contract is invalid: {error}")
        if plan.get("selected_candidate_id") is not None or plan.get("approval_required") is not True:
            raise HTTPException(409, "Only an unselected approval-required PlanBundle can be exported for review")
        if plan.get("extensions", {}).get("rooflineos", {}).get("claims_allowed") is not False:
            raise HTTPException(409, "Review package cannot include claim authorization")
    except ValueError as exc:
        raise HTTPException(409, "Persisted contract integrity check failed") from exc

    archive = build_contract_review_bundle_zip(mission, evidence_bundles, plan)
    return Response(
        content=archive,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="rooflineos-review-{plan_id.replace(":", "-")}.zip"',
            "X-Content-SHA256": hashlib.sha256(archive).hexdigest(),
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )


@router.get("/contracts/{contract_id}")
def get_contract_history(contract_id: str, authorization: str | None = Header(default=None)) -> dict:
    principal = require_principal(authorization, "mission:read", required_role="operator")
    records = platform_contract_records(contract_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    if not records:
        raise HTTPException(404, "Unknown platform contract")
    return {"contract_id": contract_id, "versions": records, "latest": records[-1]}


async def _run_in_process_benchmark(
    low_threshold: int,
    high_threshold: int,
    timeout_seconds: float,
    max_requests: int,
):
    router_pkg = BACKEND_ROOT.parent / "router"
    if str(router_pkg) not in sys.path:
        sys.path.insert(0, str(router_pkg))
    from roofline_router.benchmark import run_benchmark

    return await asyncio.wait_for(
        run_benchmark(
            low_threshold=low_threshold,
            high_threshold=high_threshold,
            prefix_chars=512,
            max_requests=max_requests,
        ),
        timeout=timeout_seconds,
    )


@router.post("/contracts/{plan_id}/verify-in-process")
async def verify_contract_plan_in_process(
    plan_id: str, body: ContractProxyVerificationRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    """Run a bounded in-process proxy check under a persisted, non-production ExecutionPlan."""
    principal = require_principal(authorization, "mission:verify", required_role="operator")
    records = platform_contract_records(plan_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    plan_record = next((item for item in reversed(records) if item["contract_type"] == "PlanBundle"), None)
    if plan_record is None:
        raise HTTPException(404, "Unknown PlanBundle")
    plan = plan_record["contract"]
    error = contract_validation_error(plan)
    if error:
        raise HTTPException(409, f"Stored PlanBundle is invalid: {error}")
    candidate = next((item for item in plan["candidates"] if item["candidate_id"] == body.candidate_id), None)
    if candidate is None:
        raise HTTPException(422, "candidate_id is not present in the PlanBundle")
    component = candidate["components"][0]
    if component.get("kind") != "simulated_serving_plan" or not component.get("simulated_feasible"):
        raise HTTPException(422, "Only a simulated feasible serving candidate can enter in-process verification")
    hysteresis = component.get("hysteresis") or {}
    low, high = hysteresis.get("b_on"), hysteresis.get("b_off")
    if not isinstance(low, int) or not isinstance(high, int) or low < 1 or high <= low:
        raise HTTPException(409, "Stored candidate lacks valid hysteresis thresholds")
    if high > 256:
        raise HTTPException(422, "In-process verification supports b_off up to 256 to preserve its request ceiling")
    body_size = len(body.model_dump_json().encode("utf-8"))
    if body_size > IN_PROCESS_VERIFY_MAX_BODY_BYTES:
        raise HTTPException(413, "In-process verification input exceeds its 512-byte ExecutionPlan ceiling")

    run_token = hashlib.sha256(f"{plan_id}:{body.idempotency_key}".encode()).hexdigest()[:32]
    run_id = f"run:{plan_id}:{run_token}"
    execution_id = f"execution:{run_id}"
    decision_id = f"decision:{plan_id}:{run_token}"
    prior_run = platform_contract_records(run_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_execution = platform_contract_records(execution_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    prior_receipt = platform_contract_records(decision_id, owner_tenant_id=principal.tenant_id, db_path=DB_PATH)
    if prior_run or prior_receipt or prior_execution:
        run_record = next((item for item in reversed(prior_run) if item["contract_type"] == "ExperimentRun"), None)
        execution_record = next((item for item in reversed(prior_execution) if item["contract_type"] == "ExecutionPlan"), None)
        receipt_record = next((item for item in reversed(prior_receipt) if item["contract_type"] == "DecisionReceipt"), None)
        if execution_record is None or run_record is None or receipt_record is None:
            raise HTTPException(409, "Idempotent workflow records are incomplete; inspect the durable ledger")
        if run_record["contract"].get("extensions", {}).get("rooflineos", {}).get("candidate_id") != body.candidate_id:
            raise HTTPException(409, "idempotency_key was already used with a different candidate")
        return {"execution_plan": execution_record["contract"], "experiment_run": run_record["contract"], "decision_receipt": receipt_record["contract"], "telemetry_mode": "in_process_mock_router", "claims_allowed": False, "deployment_authorized": False}
    attempt = 1 + max(
        (item["contract"].get("attempt", 0) for item in platform_contracts_by_parent(plan_id, "ExperimentRun", owner_tenant_id=principal.tenant_id, db_path=DB_PATH)),
        default=0,
    )
    started = datetime.now(timezone.utc)
    plan_digest = hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    key_digest = hashlib.sha256(body.idempotency_key.encode("utf-8")).hexdigest()
    execution_plan = {
        "contract_type": "ExecutionPlan", "contract_version": "1.0.0", "id": execution_id,
        "created_at": started.isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": plan["mission_ref"], "mission_sha256": plan["mission_sha256"],
        "plan_ref": plan_id, "plan_sha256": plan_digest,
        "workflow_id": "rooflineos.inprocess-router-verification", "workflow_revision": "1.0.0",
        "scope": "sandbox_experiment",
        "budgets": [
            {"resource": "input_size", "unit": "bytes", "value": IN_PROCESS_VERIFY_MAX_BODY_BYTES, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "launch"},
            {"resource": "wall_time", "unit": "seconds", "value": IN_PROCESS_VERIFY_TIMEOUT_SECONDS, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "requests", "unit": "requests", "value": IN_PROCESS_VERIFY_MAX_REQUESTS, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "tool_calls", "unit": "calls", "value": 1, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "provider_calls", "unit": "calls", "value": 0, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "external_writes", "unit": "writes", "value": 0, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
        ],
        "stop_conditions": ["Stop before execution if the input exceeds its byte ceiling.", "Stop if the adapter exceeds its request or wall-time ceiling.", "No provider calls, remote targets, or external writes are permitted.", "Hold for task evaluation and human decision after the proxy check."],
        "provider_policy": "no_provider", "approval_required": True, "execution_authorized": False,
        "extensions": {"rooflineos": {"candidate_id": body.candidate_id, "idempotency_key_sha256": key_digest}},
    }
    error = contract_validation_error(execution_plan)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid ExecutionPlan: {error}")
    try:
        append_platform_contracts([(execution_plan, [plan["mission_ref"], plan_id])],
                                  owner_tenant_id=principal.tenant_id,
                                  created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append the ExecutionPlan; no adapter was run") from exc
    report = None
    failure = None
    adapter_started = time.monotonic()
    try:
        report = await _run_in_process_benchmark(
            low,
            high,
            timeout_seconds=IN_PROCESS_VERIFY_TIMEOUT_SECONDS,
            max_requests=IN_PROCESS_VERIFY_MAX_REQUESTS,
        )
    except Exception as exc:
        failure = "in-process verification failed or exceeded the 10-second wall-time budget"
        failure_type = type(exc).__name__
    verifiers = []
    observations = [
        {
            "metric": metric,
            "unit": unit,
            "availability": "unavailable",
            "value": None,
            "evidence_class": "unavailable",
            "unavailable_reason": reason,
        }
        for metric, unit, reason in (
            ("task_quality", "score", "The in-process mock-router check does not execute the declared user task or task evaluator."),
            ("ttft", "ms", "The in-process benchmark reports router request latency, not model time to first token."),
            ("tpot", "ms", "The in-process benchmark has no per-token model timing."),
            ("target_hardware_telemetry", "record", "Only in-process mock workers ran; no target hardware was contacted."),
        )
    ]
    if report is not None:
        checks = {
            "request_count": report.total_requests >= 50,
            "request_ceiling": report.total_requests <= IN_PROCESS_VERIFY_MAX_REQUESTS,
            "hysteresis_toggles": report.speculation_toggles >= 1,
            "both_policy_states": report.speculation_on_requests > 0 and report.speculation_off_requests > 0,
            "prefix_affinity": report.prefix_hit_rate > 0.5,
        }
        verifiers = [{"name": name, "status": "passed" if result else "failed", "result_ref": None} for name, result in checks.items()]
        values = [
            ("request_count", "requests", report.total_requests),
            ("p50_router_latency", "ms", report.p50_latency_ms),
            ("p95_router_latency", "ms", report.p95_latency_ms),
            ("prefix_hit_rate", "ratio", report.prefix_hit_rate),
            ("speculation_toggles", "toggles", report.speculation_toggles),
            ("speculation_on_requests", "requests", report.speculation_on_requests),
            ("speculation_off_requests", "requests", report.speculation_off_requests),
        ]
        observations.extend([{
            "metric": metric, "unit": unit, "availability": "available", "value": float(value),
            "evidence_class": "in_process", "evidence_refs": [], "unavailable_reason": None,
        } for metric, unit, value in values])
    else:
        verifiers = [{"name": "in_process_benchmark", "status": "failed", "result_ref": failure_type}]

    run = {
        "contract_type": "ExperimentRun", "contract_version": "1.0.0", "id": run_id,
        "created_at": started.isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": plan["mission_ref"], "plan_ref": plan_id,
        "status": "passed" if report is not None and all(item["status"] == "passed" for item in verifiers) else "failed",
        "environment": {"mode": "in_process_proxy", "host": None},
        "budgets": {"wall_time_seconds": IN_PROCESS_VERIFY_TIMEOUT_SECONDS, "tokens": None, "tool_calls": 1, "cost_usd": None},
        "verifiers": verifiers, "artifacts": [], "observations": observations, "attempt": attempt,
        "extensions": {"rooflineos": {
            "candidate_id": body.candidate_id,
            "idempotency_key_sha256": key_digest,
            "execution_plan_ref": execution_id,
            "execution_plan_sha256": hashlib.sha256(json.dumps(execution_plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest(),
            "telemetry_mode": "in_process_mock_router",
            "actual_resource_use": {
                "wall_time_seconds": round(time.monotonic() - adapter_started, 6),
                "requests": report.total_requests if report is not None else None,
                "tool_calls": 1,
                "provider_calls": 0,
                "external_writes": 0,
                "evidence_class": "in_process",
            },
        }},
    }
    error = contract_validation_error(run)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid ExperimentRun: {error}")
    run_passed = run["status"] == "passed"
    receipt_rationale = (
        "The bounded in-process mock-router checks passed. This run does not evaluate the user task or measure target hardware; hold for task evaluation and supported target telemetry."
        if run_passed else (failure or "One or more in-process mock-router verifiers failed; preserve this run and hold for review.")
    )
    receipt = {
        "contract_type": "DecisionReceipt", "contract_version": "1.0.0", "id": decision_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": plan["mission_ref"], "plan_ref": plan_id, "run_refs": [run_id],
        "decision": "hold", "rationale": receipt_rationale,
        "gate_status": "incomplete" if run_passed else "failed", "approvals": [], "claims_allowed": False,
        "extensions": {"rooflineos": {"execution_plan_ref": execution_id, "execution_plan_sha256": hashlib.sha256(json.dumps(execution_plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest(), "execution_authorized": False}},
    }
    error = contract_validation_error(receipt)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid DecisionReceipt: {error}")
    try:
        append_platform_contracts([
            (run, [plan["mission_ref"], plan_id]),
            (receipt, [plan["mission_ref"], plan_id, run_id]),
        ], owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append ExperimentRun and DecisionReceipt") from exc
    return {"execution_plan": execution_plan, "experiment_run": run, "decision_receipt": receipt, "telemetry_mode": "in_process_mock_router", "claims_allowed": False, "deployment_authorized": False}


@router.post("/compile")
def compile_mission_endpoint(req: MissionCompileRequest) -> dict:
    res = compile_mission(**req.model_dump())
    run_id = log_simulation_run(
        module="mission_compiler",
        hardware_id=req.hardware_id,
        request_obj=req.model_dump(),
        summary_obj={"verdict": res["verdict"], "stages": len(res["stages"]), "kill_criterion": res["kill_criterion"]},
        passed_kill=res["verdict"] == "SIMULATED_FEASIBLE",
    )
    res["run_id"] = run_id
    return res


@router.post("/compare")
def compare_mission_hardware(req: MissionCompileRequest) -> dict:
    payload = req.model_dump()
    payload.pop("hardware_id", None)
    return compare_hardware_for_mission(**payload)


@router.post("/export-bundle")
def export_mission_bundle(req: MissionCompileRequest) -> Response:
    compiled = compile_mission(**req.model_dump())
    zip_bytes = build_mission_bundle_zip(compiled)
    filename = f"rooflineos-{compiled['modality']}-{compiled['hardware_id']}.zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/verify-live")
async def verify_mission_live_proxy(req: MissionCompileRequest) -> dict:
    """Compile the mission, boot an in-process roofline-router with its exact hysteresis thresholds, and return a live verification receipt."""
    compiled = compile_mission(**req.model_dump())
    hyst = compiled["hysteresis"]

    router_pkg = BACKEND_ROOT.parent / "router"
    if str(router_pkg) not in sys.path:
        sys.path.insert(0, str(router_pkg))

    from roofline_router.benchmark import run_benchmark

    report = await run_benchmark(
        low_threshold=int(hyst["b_on"]),
        high_threshold=int(hyst["b_off"]),
        prefix_chars=512,
    )
    parsed_prom = parse_prometheus_text(report.prometheus_metrics)
    verified = (
        report.total_requests >= 50
        and report.speculation_toggles >= 1
        and report.speculation_on_requests > 0
        and report.speculation_off_requests > 0
        and report.prefix_hit_rate > 0.5
    )
    summary = {
        "total_requests": report.total_requests,
        "p50_ms": round(report.p50_latency_ms, 2),
        "p95_ms": round(report.p95_latency_ms, 2),
        "p99_ms": round(report.p99_latency_ms, 2),
        "prefix_hits": report.prefix_hits,
        "prefix_hit_rate_pct": round(report.prefix_hit_rate * 100.0, 1),
        "speculation_on_requests": report.speculation_on_requests,
        "speculation_off_requests": report.speculation_off_requests,
        "speculation_toggles": report.speculation_toggles,
        "worker_distribution": report.worker_counts,
    }
    run_id = log_simulation_run(
        module="mission_live_verify",
        hardware_id=req.hardware_id,
        request_obj=req.model_dump(),
        summary_obj={"verified": verified, "hysteresis": hyst, **summary},
        passed_kill=verified,
    )
    return {
        "telemetry_mode": "live_router_in_process_proxy",
        "claims_allowed": False,
        "deployment_authorized": False,
        "run_id": run_id,
        "mission_name": compiled["mission_name"],
        "hardware_name": compiled["hardware_name"],
        "compiled_verdict": compiled["verdict"],
        "compiled_hysteresis": hyst,
        "verified": verified,
        "summary": summary,
        "parsed_prometheus": parsed_prom,
    }
