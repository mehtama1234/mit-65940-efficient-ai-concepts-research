"""Unified Mission Compiler router (/api/v1/mission/*)."""
from __future__ import annotations

import sys

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.config import BACKEND_ROOT
from app.db import log_simulation_run
from app.services.live_adapter import parse_prometheus_text
from app.services.mission_compiler import (
    MISSION_PRESETS,
    build_mission_bundle_zip,
    compare_hardware_for_mission,
    compile_mission,
)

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


@router.get("/presets")
def get_presets() -> dict:
    return {"presets": list(MISSION_PRESETS.values())}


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
