"""Unified Mission Compiler router (/api/v1/mission/*)."""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, ValidationError as PydanticValidationError

from app.config import BACKEND_ROOT, DB_PATH, HARDWARE_CATALOG
from app.db import append_platform_contracts, log_simulation_run, platform_contract_records, platform_contracts_by_parent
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


class ContractProxyVerificationRequest(BaseModel):
    candidate_id: str = Field(min_length=1, max_length=160)
    idempotency_key: str = Field(min_length=1, max_length=160)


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
    prior_plans = platform_contract_records(plan_id, db_path=DB_PATH)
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
        append_platform_contracts(records, db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append platform contracts; no plan was returned") from exc
    return plan


@router.get("/contracts/{contract_id}")
def get_contract_history(contract_id: str) -> dict:
    records = platform_contract_records(contract_id, db_path=DB_PATH)
    if not records:
        raise HTTPException(404, "Unknown platform contract")
    return {"contract_id": contract_id, "versions": records, "latest": records[-1]}


async def _run_in_process_benchmark(low_threshold: int, high_threshold: int, timeout_seconds: float):
    router_pkg = BACKEND_ROOT.parent / "router"
    if str(router_pkg) not in sys.path:
        sys.path.insert(0, str(router_pkg))
    from roofline_router.benchmark import run_benchmark

    return await asyncio.wait_for(
        run_benchmark(low_threshold=low_threshold, high_threshold=high_threshold, prefix_chars=512),
        timeout=timeout_seconds,
    )


@router.post("/contracts/{plan_id}/verify-in-process")
async def verify_contract_plan_in_process(plan_id: str, body: ContractProxyVerificationRequest) -> dict:
    """Run a bounded mock-router check, persist its result, and issue a hold receipt."""
    records = platform_contract_records(plan_id, db_path=DB_PATH)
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

    run_token = hashlib.sha256(f"{plan_id}:{body.idempotency_key}".encode()).hexdigest()[:32]
    run_id = f"run:{plan_id}:{run_token}"
    decision_id = f"decision:{plan_id}:{run_token}"
    prior_run = platform_contract_records(run_id, db_path=DB_PATH)
    prior_receipt = platform_contract_records(decision_id, db_path=DB_PATH)
    if prior_run or prior_receipt:
        run_record = next((item for item in reversed(prior_run) if item["contract_type"] == "ExperimentRun"), None)
        receipt_record = next((item for item in reversed(prior_receipt) if item["contract_type"] == "DecisionReceipt"), None)
        if run_record is None or receipt_record is None:
            raise HTTPException(409, "Idempotent workflow records are incomplete; inspect the durable ledger")
        if run_record["contract"].get("extensions", {}).get("rooflineos", {}).get("candidate_id") != body.candidate_id:
            raise HTTPException(409, "idempotency_key was already used with a different candidate")
        return {"experiment_run": run_record["contract"], "decision_receipt": receipt_record["contract"], "telemetry_mode": "in_process_proxy", "claims_allowed": False}
    attempt = 1 + max(
        (item["contract"].get("attempt", 0) for item in platform_contracts_by_parent(plan_id, "ExperimentRun", db_path=DB_PATH)),
        default=0,
    )
    started = datetime.now(timezone.utc)
    report = None
    failure = None
    try:
        report = await _run_in_process_benchmark(low, high, timeout_seconds=10.0)
    except Exception as exc:
        failure = "in-process verification failed or exceeded the 10-second wall-time budget"
        failure_type = type(exc).__name__
    verifiers = []
    observations = []
    if report is not None:
        checks = {
            "request_count": report.total_requests >= 50,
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
        observations = [{
            "metric": metric, "unit": unit, "availability": "available", "value": float(value),
            "evidence_class": "in_process", "evidence_refs": [], "unavailable_reason": None,
        } for metric, unit, value in values]
    else:
        verifiers = [{"name": "in_process_benchmark", "status": "failed", "result_ref": failure_type}]

    run = {
        "contract_type": "ExperimentRun", "contract_version": "1.0.0", "id": run_id,
        "created_at": started.isoformat(),
        "producer": {"system": "rooflineos", "version": "0.3.0", "repository": "https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research", "revision": producer_revision()},
        "mission_ref": plan["mission_ref"], "plan_ref": plan_id,
        "status": "passed" if report is not None and all(item["status"] == "passed" for item in verifiers) else "failed",
        "environment": {"mode": "in_process_proxy", "host": None},
        "budgets": {"wall_time_seconds": 10.0, "tokens": None, "tool_calls": 1, "cost_usd": None},
        "verifiers": verifiers, "artifacts": [], "observations": observations, "attempt": attempt,
        "extensions": {"rooflineos": {"candidate_id": body.candidate_id, "idempotency_key_sha256": hashlib.sha256(body.idempotency_key.encode()).hexdigest()}},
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
    }
    error = contract_validation_error(receipt)
    if error:
        raise HTTPException(500, f"RooflineOS produced an invalid DecisionReceipt: {error}")
    try:
        append_platform_contracts([
            (run, [plan["mission_ref"], plan_id]),
            (receipt, [plan["mission_ref"], plan_id, run_id]),
        ], db_path=DB_PATH)
    except Exception as exc:
        raise HTTPException(503, "Could not durably append ExperimentRun and DecisionReceipt") from exc
    return {"experiment_run": run, "decision_receipt": receipt, "telemetry_mode": "in_process_proxy", "claims_allowed": False}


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
