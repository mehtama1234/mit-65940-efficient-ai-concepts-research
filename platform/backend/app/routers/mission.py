"""Unified Mission Compiler router (/api/v1/mission/*)."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, ValidationError as PydanticValidationError

from app.config import BACKEND_ROOT, HARDWARE_CATALOG
from app.db import log_simulation_run
from app.services.live_adapter import parse_prometheus_text
from app.services.mission_compiler import (
    MISSION_PRESETS,
    build_mission_bundle_zip,
    compare_hardware_for_mission,
    compile_mission,
)
from app.services.platform_contracts import contract_validation_error, producer_revision

router = APIRouter(prefix="/api/v1/mission", tags=["mission"])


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


@router.post("/compile-contract")
def compile_contract_mission(body: ContractMissionRequest) -> dict:
    """Compile a versioned serving mission with pinned evidence into a simulated PlanBundle."""
    mission = body.mission_spec
    error = contract_validation_error(mission)
    if error:
        raise HTTPException(422, f"Invalid MissionSpec: {error}")
    for bundle in body.evidence_bundles:
        error = contract_validation_error(bundle)
        if error:
            raise HTTPException(422, f"Invalid EvidenceBundle: {error}")

    if mission["workload"]["family"] != "serving":
        raise HTTPException(422, "This contract compiler currently supports the serving mission family only")
    if mission.get("risk_class", "analysis") not in {"analysis", "sandbox_experiment"}:
        raise HTTPException(422, "This compiler only emits non-executing analysis or sandbox plans")
    if not mission["workload"].get("task_evaluation_ref"):
        raise HTTPException(422, "Serving MissionSpec requires a task_evaluation_ref before planning")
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

    workload = mission["workload"]
    profile = workload["profile"]
    if profile.get("profile_version") != "rooflineos.serving.v1":
        raise HTTPException(422, "Serving workload profile_version must be rooflineos.serving.v1")
    required_profile = {"hardware_id", "model_params_b", "num_devices"}
    missing = sorted(required_profile.difference(profile))
    if missing:
        raise HTTPException(422, f"Serving workload profile is missing required fields: {', '.join(missing)}")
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
                "simulated_feasible": row["verdict"] == "READY_TO_DEPLOY",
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
    return plan


@router.post("/compile")
def compile_mission_endpoint(req: MissionCompileRequest) -> dict:
    res = compile_mission(**req.model_dump())
    run_id = log_simulation_run(
        module="mission_compiler",
        hardware_id=req.hardware_id,
        request_obj=req.model_dump(),
        summary_obj={"verdict": res["verdict"], "stages": len(res["stages"]), "kill_criterion": res["kill_criterion"]},
        passed_kill=res["verdict"] == "READY_TO_DEPLOY",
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
        "run_id": run_id,
        "mission_name": compiled["mission_name"],
        "hardware_name": compiled["hardware_name"],
        "compiled_verdict": compiled["verdict"],
        "compiled_hysteresis": hyst,
        "verified": verified,
        "summary": summary,
        "parsed_prometheus": parsed_prom,
    }
