"""Pure helper, validation, and contract-formatting utilities for the Mission Compiler router."""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from app.config import HARDWARE_CATALOG

ROOFLINEOS_PRODUCER_VERSION = "0.3.0"
ROOFLINEOS_REPOSITORY_URL = "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research"
_SHA256_RE = re.compile(r"[a-f0-9]{64}")

LATENCY_SCOPE_DESCRIPTION = (
    "Evaluator-host wall clock from immediately before each HTTP POST until the complete response body is parsed; "
    "includes network transit, server queue/compute time, response transit, and JSON parse; "
    "excludes suite scheduling and target-internal TTFT/TPOT."
)


def linear_percentile(values: list[float], percentile: float) -> float | None:
    """Compute a linear-interpolated percentile rounded to 3 decimal places."""
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    value = ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    return round(value, 3)


def canonical_json_bytes(value: Any, *, ensure_ascii: bool = True) -> bytes:
    """Serialize a JSON-compatible object deterministically with sorted keys."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=ensure_ascii).encode("utf-8")


def canonical_sha256(value: Any, *, ensure_ascii: bool = True) -> str:
    """Compute the SHA-256 hex digest of a deterministically serialized JSON object."""
    return hashlib.sha256(canonical_json_bytes(value, ensure_ascii=ensure_ascii)).hexdigest()


def build_producer_metadata(revision: str) -> dict[str, str]:
    """Construct the standard RooflineOS producer block for platform contracts."""
    return {
        "system": "rooflineos",
        "version": ROOFLINEOS_PRODUCER_VERSION,
        "repository": ROOFLINEOS_REPOSITORY_URL,
        "revision": revision,
    }


def build_evidence_digests(bundles: dict[str, dict], refs: set[str]) -> dict[str, str]:
    """Compute canonical SHA-256 digests for each referenced EvidenceBundle."""
    return {bundle_id: canonical_sha256(bundles[bundle_id]) for bundle_id in sorted(refs)}


def compute_plan_id(
    mission_sha256: str,
    evidence_digests: dict[str, str],
    revision: str,
    *,
    profile_key: str | None = None,
    profile: dict | None = None,
) -> str:
    """Compute a deterministic PlanBundle ID from mission, evidence digests, revision, and optional profile."""
    seed: dict[str, Any] = {
        "mission_sha256": mission_sha256,
        "evidence_bundle_sha256": evidence_digests,
        "compiler": revision,
    }
    if profile_key is not None and profile is not None:
        seed[profile_key] = profile
    return "plan:" + canonical_sha256(seed)[:32]


def build_latency_summary(
    durations: list[float],
    case_count: int,
    *,
    runtime_timing_measured: bool,
) -> dict[str, Any]:
    """Format the latency summary block for task evaluation reports."""
    latency_evidence_class = "measured" if runtime_timing_measured else "operator_supplied"
    return {
        "metric": "evaluator_client_round_trip_p95",
        "unit": "ms",
        "p50_ms": linear_percentile(durations, 0.50),
        "p95_ms": linear_percentile(durations, 0.95),
        "sample_count": len(durations),
        "case_count": case_count,
        "evidence_class": latency_evidence_class if durations else "unavailable",
        "scope": LATENCY_SCOPE_DESCRIPTION,
    }


def required_slo(mission: dict, names: set[str]) -> float:
    """Extract and validate a single positive lte millisecond SLO constraint."""
    matches = [c for c in mission["constraints"] if c["name"].strip().lower() in names]
    if len(matches) != 1 or matches[0]["operator"] != "lte" or matches[0]["unit"].lower() != "ms":
        raise HTTPException(422, f"MissionSpec must declare one lte millisecond constraint for {sorted(names)[0]}")
    value = matches[0]["value"]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise HTTPException(422, f"MissionSpec constraint {matches[0]['name']} must have a positive numeric value")
    return float(value)


def required_task_quality_floor(mission: dict) -> float:
    """Extract and validate the required gte task_quality ratio constraint."""
    matches = [c for c in mission["constraints"] if c["name"].strip().lower() == "task_quality"]
    if len(matches) != 1 or matches[0]["operator"] != "gte" or matches[0]["unit"].lower() != "ratio":
        raise HTTPException(422, "MissionSpec must declare one gte task_quality constraint in ratio units")
    value = matches[0]["value"]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise HTTPException(422, "MissionSpec task_quality constraint must be a ratio from 0 through 1")
    return float(value)


def validate_evidence_bundle_hashes(
    mission: dict,
    evidence_bundles: list[dict],
    required_hashes: set[str],
    *,
    family_label: str,
    missing_hashes_message: str,
) -> tuple[set[str], dict[str, dict]]:
    """Verify every MissionSpec evidence_bundle_ref resolves and pins all required source SHA-256 digests."""
    refs = set(mission["evidence_bundle_refs"])
    bundles = {bundle["id"]: bundle for bundle in evidence_bundles}
    if not refs or refs != refs.intersection(bundles):
        raise HTTPException(422, f"Every {family_label} MissionSpec evidence_bundle_ref must resolve to a supplied EvidenceBundle")
    source_hashes = {
        source.get("sha256")
        for bundle_id in refs
        for source in bundles[bundle_id].get("sources", [])
        if isinstance(source, dict)
    }
    if not required_hashes.issubset(source_hashes):
        raise HTTPException(422, missing_hashes_message)
    return refs, bundles


def validate_precision_profile_and_constraints(
    mission: dict,
    evidence_bundles: list[dict],
) -> tuple[dict, float, set[str], dict[str, dict]]:
    """Validate a precision MissionSpec profile, constraints, and pinned evidence hashes."""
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
        if not isinstance(profile[key], str) or not _SHA256_RE.fullmatch(profile[key]):
            raise HTTPException(422, f"Precision workload profile must pin {key}")
    case_count = profile["task_evaluation_case_count"]
    if isinstance(case_count, bool) or not isinstance(case_count, int) or not 1 <= case_count <= 10000:
        raise HTTPException(422, "Precision task_evaluation_case_count must be an integer from 1 through 10000")
    if (
        not isinstance(profile["compiler_id"], str) or not profile["compiler_id"].strip()
        or len(profile["compiler_id"]) > 160 or not isinstance(profile["compiler_version"], str)
        or not profile["compiler_version"].strip() or len(profile["compiler_version"]) > 160
    ):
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
    required_task_quality_floor(mission)
    memory_limits = [item for item in mission["constraints"] if item["name"].strip().lower() == "weight_memory_gb"]
    if (
        len(memory_limits) != 1 or memory_limits[0]["operator"] != "lte"
        or memory_limits[0]["unit"].strip().lower() != "gb"
        or isinstance(memory_limits[0]["value"], bool)
        or not isinstance(memory_limits[0]["value"], (int, float))
        or memory_limits[0]["value"] <= 0
    ):
        raise HTTPException(422, "Precision MissionSpec must declare one positive lte weight_memory_gb constraint")

    refs, bundles = validate_evidence_bundle_hashes(
        mission,
        evidence_bundles,
        {profile["source_checkpoint_sha256"], profile["calibration_data_sha256"], profile["task_evaluation_sha256"]},
        family_label="precision",
        missing_hashes_message="Precision checkpoint, calibration data, and task suite hashes must resolve to pinned EvidenceBundle sources",
    )
    memory_budget_gb = min(float(memory_limits[0]["value"]), HARDWARE_CATALOG[profile["hardware_id"]]["hbm_gb"])
    return profile, memory_budget_gb, refs, bundles


def validate_edge_profile_and_constraints(
    mission: dict,
    evidence_bundles: list[dict],
) -> tuple[dict, float, float, float, set[str], dict[str, dict]]:
    """Validate an edge MissionSpec profile, constraints, and pinned evidence hashes."""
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
        if not isinstance(profile[key], str) or not _SHA256_RE.fullmatch(profile[key]):
            raise HTTPException(422, f"Edge workload profile must pin {key}")
    case_count = profile["task_evaluation_case_count"]
    if isinstance(case_count, bool) or not isinstance(case_count, int) or not 1 <= case_count <= 10000:
        raise HTTPException(422, "Edge task_evaluation_case_count must be an integer from 1 through 10000")
    for key, minimum, maximum in (
        ("flash_budget_kb", 64.0, 16384.0),
        ("sram_budget_kb", 32.0, 4096.0),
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
    required_task_quality_floor(mission)
    bounds = {
        "flash_budget_kb": ("lte", "kb"),
        "sram_budget_kb": ("lte", "kb"),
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

    refs, bundles = validate_evidence_bundle_hashes(
        mission,
        evidence_bundles,
        {profile["model_artifact_sha256"], profile["sensor_workload_sha256"], profile["task_evaluation_sha256"]},
        family_label="edge",
        missing_hashes_message="Edge artifact, sensor workload, and task suite hashes must resolve to pinned EvidenceBundle sources",
    )
    declared_flash_kb = min(float(profile["flash_budget_kb"]), limits["flash_budget_kb"])
    declared_sram_kb = min(float(profile["sram_budget_kb"]), limits["sram_budget_kb"])
    declared_latency_ms = min(float(profile["latency_budget_ms"]), limits["latency_ms"])
    return profile, declared_flash_kb, declared_sram_kb, declared_latency_ms, refs, bundles


def validate_visual_profile_and_constraints(
    mission: dict,
    evidence_bundles: list[dict],
) -> tuple[dict, float, float, set[str], dict[str, dict]]:
    """Validate a visual/video MissionSpec profile, constraints, and pinned evidence hashes."""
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
        if not isinstance(profile[key], str) or not _SHA256_RE.fullmatch(profile[key]):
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
    required_task_quality_floor(mission)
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

    refs, bundles = validate_evidence_bundle_hashes(
        mission,
        evidence_bundles,
        {profile["model_checkpoint_sha256"], profile["input_assets_sha256"], profile["task_evaluation_sha256"]},
        family_label="visual",
        missing_hashes_message="Visual checkpoint, input assets, and task suite hashes must resolve to pinned EvidenceBundle sources",
    )
    return profile, latency_limit, vram_limit, refs, bundles


def validate_training_profile_and_constraints(
    mission: dict,
    evidence_bundles: list[dict],
) -> tuple[dict, str, float, set[str], dict[str, dict]]:
    """Validate a training/adaptation MissionSpec profile, constraints, and pinned evidence hashes."""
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
    required = common | (
        {"num_gpus", "gpus_per_node", "intra_node_bw_gbps", "inter_node_bw_gbps", "microbatches"}
        if mode == "pretrain"
        else set()
    )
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
        if not isinstance(profile[key], str) or not _SHA256_RE.fullmatch(profile[key]):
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
    required_task_quality_floor(mission)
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
            "num_gpus": (1, 2048),
            "gpus_per_node": (1, 16),
            "microbatches": (4, 256),
        }
        for key, (minimum, maximum) in bounds.items():
            value = profile[key]
            if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
                raise HTTPException(422, f"Training {key} must be an integer from {minimum} through {maximum}")
        for key, minimum, maximum in (("intra_node_bw_gbps", 50, 3600), ("inter_node_bw_gbps", 10, 800)):
            value = profile[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= maximum:
                raise HTTPException(422, f"Training {key} must be between {minimum} and {maximum}")

    refs, bundles = validate_evidence_bundle_hashes(
        mission,
        evidence_bundles,
        {profile["model_checkpoint_sha256"], profile["dataset_split_sha256"], profile["task_evaluation_sha256"]},
        family_label="training",
        missing_hashes_message="Training checkpoint, dataset split, and task suite hashes must resolve to pinned EvidenceBundle sources",
    )
    return profile, mode, memory_limit, refs, bundles


def compile_session_csrf_token(session_token: str) -> str:
    """Derive an HMAC-SHA256 CSRF token bound to the compile session token."""
    secret = os.environ.get("ROOFLINEOS_COMPILE_CSRF_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        raise HTTPException(503, "RooflineOS compile-session CSRF protection is not configured")
    return hmac.new(secret.encode("utf-8"), session_token.encode("utf-8"), hashlib.sha256).hexdigest()


def require_compile_session_csrf(request: Request, session_token: str, csrf_token: str | None) -> None:
    """Validate browser Origin and CSRF token for cookie-authenticated compile requests."""
    expected_origin = os.environ.get("ROOFLINEOS_SESSION_ORIGIN", "").rstrip("/")
    parsed_origin = urlsplit(expected_origin)
    local_profile = os.environ.get("PLATFORM_ENVIRONMENT", "production").casefold() in {"local", "test"}
    if (
        not expected_origin
        or parsed_origin.scheme not in ({"https", "http"} if local_profile else {"https"})
        or not parsed_origin.netloc
        or parsed_origin.username
        or parsed_origin.password
        or parsed_origin.path
        or parsed_origin.query
        or parsed_origin.fragment
    ):
        raise HTTPException(503, "RooflineOS browser-session origin is not configured")
    if request.headers.get("origin") != expected_origin:
        raise HTTPException(403, "RooflineOS browser-session requests must use the configured same origin")
    expected_token = compile_session_csrf_token(session_token)
    if not csrf_token or not hmac.compare_digest(csrf_token, expected_token):
        raise HTTPException(403, "A valid RooflineOS compile-session CSRF token is required")


def build_plan_bundle(
    *,
    plan_id: str,
    mission_ref: str,
    mission_sha256: str,
    candidates: list[dict],
    telemetry_mode: str,
    evidence_digests: dict[str, str],
    simulated_verdicts: dict[str, str],
    revision: str,
    include_execution_flags: bool = True,
) -> dict[str, Any]:
    """Construct a non-executing, approval-required PlanBundle contract."""
    roofline_ext: dict[str, Any] = {
        "telemetry_mode": telemetry_mode,
        "claims_allowed": False,
        "evidence_bundle_sha256": evidence_digests,
        "simulated_verdicts": simulated_verdicts,
    }
    if include_execution_flags:
        roofline_ext["execution_authorized"] = False
        roofline_ext["target_identity_verified"] = False
    return {
        "contract_type": "PlanBundle",
        "contract_version": "1.0.0",
        "id": plan_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "producer": build_producer_metadata(revision),
        "mission_ref": mission_ref,
        "mission_sha256": mission_sha256,
        "candidates": candidates,
        "selected_candidate_id": None,
        "approval_required": True,
        "extensions": {"rooflineos": roofline_ext},
    }


def build_in_process_execution_plan(
    *,
    execution_id: str,
    started: datetime,
    revision: str,
    mission_ref: str,
    mission_sha256: str,
    plan_id: str,
    plan_digest: str,
    candidate_id: str,
    key_digest: str,
    max_body_bytes: int,
    timeout_seconds: int,
    max_requests: int,
) -> dict[str, Any]:
    """Construct the bounded, non-production ExecutionPlan for in-process router verification."""
    return {
        "contract_type": "ExecutionPlan",
        "contract_version": "1.0.0",
        "id": execution_id,
        "created_at": started.isoformat(),
        "producer": build_producer_metadata(revision),
        "mission_ref": mission_ref,
        "mission_sha256": mission_sha256,
        "plan_ref": plan_id,
        "plan_sha256": plan_digest,
        "workflow_id": "rooflineos.inprocess-router-verification",
        "workflow_revision": "1.0.0",
        "scope": "sandbox_experiment",
        "budgets": [
            {"resource": "input_size", "unit": "bytes", "value": max_body_bytes, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "launch"},
            {"resource": "wall_time", "unit": "seconds", "value": timeout_seconds, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "requests", "unit": "requests", "value": max_requests, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "tool_calls", "unit": "calls", "value": 1, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "provider_calls", "unit": "calls", "value": 0, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
            {"resource": "external_writes", "unit": "writes", "value": 0, "scope": "per_run", "classification": "hard_ceiling", "provenance": "workflow_policy", "enforcement_point": "adapter"},
        ],
        "stop_conditions": [
            "Stop before execution if the input exceeds its byte ceiling.",
            "Stop if the adapter exceeds its request or wall-time ceiling.",
            "No provider calls, remote targets, or external writes are permitted.",
            "Hold for task evaluation and human decision after the proxy check.",
        ],
        "provider_policy": "no_provider",
        "approval_required": True,
        "execution_authorized": False,
        "extensions": {"rooflineos": {"candidate_id": candidate_id, "idempotency_key_sha256": key_digest}},
    }


def build_in_process_benchmark_observations_and_verifiers(
    report: Any,
    *,
    max_requests: int,
    failure_type: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Format observations and verifiers from an in-process router benchmark report."""
    observations: list[dict[str, Any]] = [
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
            "request_ceiling": report.total_requests <= max_requests,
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
        observations.extend([
            {
                "metric": metric,
                "unit": unit,
                "availability": "available",
                "value": float(value),
                "evidence_class": "in_process",
                "evidence_refs": [],
                "unavailable_reason": None,
            }
            for metric, unit, value in values
        ])
    else:
        verifiers = [{"name": "in_process_benchmark", "status": "failed", "result_ref": failure_type}]
    return observations, verifiers


def build_live_verify_summary(report: Any) -> tuple[bool, dict[str, Any]]:
    """Compute the verified boolean and summary metrics dict for /verify-live."""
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
    return verified, summary
