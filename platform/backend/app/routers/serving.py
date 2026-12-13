"""Serving Plane & Regime Controller router (REST + 5 Hz SSE stream)."""
from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
import httpx

from app.config import HARDWARE_CATALOG
from app.db import log_simulation_run
from app.physics.roofline import compute_roofline, flash_attention_traffic
from app.services.live_adapter import LiveMetricsAdapter
from app.services.regime_controller import run_serving_simulation
from app.services.router_fleet import TIMEOUT, inspect_target, normalize_target, validate_allowed_target, validate_policy
from app.services.identity import require_principal

router = APIRouter(prefix="/api/v1/serving", tags=["serving"])


class ServingSimRequest(BaseModel):
    hardware_id: str = "h100_sxm_80gb"
    num_gpus: int = Field(default=8, ge=1, le=512)
    model_params_b: float = Field(default=70.0, ge=1.0, le=1000.0)
    slo_ttft_ms: float = Field(default=500.0, ge=20.0, le=10000.0)
    slo_tpot_ms: float = Field(default=40.0, ge=5.0, le=500.0)
    workload_profile: str = "mixed_chat_and_coding_agents"
    kv_block_size: int = Field(default=16, ge=4, le=256)
    enable_duo_attention: bool = True
    retrieval_head_ratio: float = Field(default=0.25, ge=0.05, le=1.0)

    @field_validator("hardware_id")
    @classmethod
    def _validate_hardware_id(cls, value: str) -> str:
        if value not in HARDWARE_CATALOG:
            raise ValueError(f"Unknown hardware_id '{value}'. Supported: {', '.join(sorted(HARDWARE_CATALOG))}")
        return value


class FleetTargetsRequest(BaseModel):
    targets: list[str] = Field(min_length=1, max_length=16)


class FleetPolicyRequest(FleetTargetsRequest):
    b_on: int = Field(ge=0, le=100_000)
    b_off: int = Field(ge=1, le=100_000)
    prefix_chars: int = Field(ge=1, le=16_384)

    def validate_thresholds(self) -> None:
        validate_policy(self.b_on, self.b_off, self.prefix_chars)


@router.post("/simulate")
def simulate_serving(req: ServingSimRequest, authorization: str | None = Header(default=None)) -> dict:
    principal = require_principal(authorization, "serving:simulate", required_role="operator")
    res = run_serving_simulation(**req.model_dump())
    run_id = log_simulation_run(
        module="serving",
        hardware_id=req.hardware_id,
        request_obj=req.model_dump(),
        summary_obj=res["summary"],
        passed_kill=res["summary"]["kill_criterion_passed"],
        events=res["events"],
        owner_tenant_id=principal.tenant_id,
        created_by_subject=principal.subject,
    )
    res["run_id"] = run_id
    return res


@router.get("/roofline")
def get_roofline_curve(
    hardware_id: str = "h100_sxm_80gb",
    hidden_dim: int = Query(default=4096, ge=64, le=65536),
    seq_len: int = Query(default=4096, ge=1, le=1_048_576),
) -> dict:
    if hardware_id not in HARDWARE_CATALOG:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown hardware_id '{hardware_id}'. Supported: {', '.join(sorted(HARDWARE_CATALOG))}",
        )
    batches = [1, 4, 16, 32, 64, 128, 256, 512, 1024]
    points = [compute_roofline(hardware_id=hardware_id, batch_tokens=b, hidden_dim=hidden_dim) for b in batches]
    flash = flash_attention_traffic(seq_len=seq_len)
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "hardware_id": hardware_id,
        "ridge_point_flops_per_byte": points[0]["ridge_point_flops_per_byte"],
        "peak_tflops": points[0]["peak_tflops"],
        "hbm_bw_tb_s": points[0]["hbm_bw_tb_s"],
        "points": points,
        "flash_attention": flash,
    }


@router.get("/live-metrics")
def get_live_metrics(
    prometheus_url: str | None = None,
    hardware_id: str = "h100_sxm_80gb",
) -> dict:
    return LiveMetricsAdapter.fetch(prometheus_url=prometheus_url, hardware_id=hardware_id)


@router.post("/fleet/status")
async def inspect_router_fleet(req: FleetTargetsRequest, authorization: str | None = Header(default=None)) -> dict:
    """Poll status and Prometheus metrics for an operator-selected router fleet."""
    from fastapi import HTTPException

    principal = require_principal(authorization, "serving:fleet-read", required_role="operator")
    try:
        targets = list(dict.fromkeys(normalize_target(t) for t in req.targets))
        for target in targets:
            validate_allowed_target(target)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False) as client:
        results = await asyncio.gather(*(inspect_target(client, target) for target in targets))
    ok = all(item["ok"] for item in results)
    log_simulation_run(
        module="router_fleet_status", hardware_id="router_fleet",
        request_obj={"targets": targets},
        summary_obj={"telemetry_mode": "live_router_http", "claims_allowed": False, "ok": ok, "targets": results},
        passed_kill=ok, owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
    )
    return {"telemetry_mode": "live_router_http", "claims_allowed": False,
            "ok": ok, "targets": results}


@router.post("/fleet/policy")
async def apply_router_fleet_policy(req: FleetPolicyRequest, authorization: str | None = Header(default=None)) -> dict:
    """Hold remote policy writes until authorization, canary, and rollback controls are implemented."""
    from fastapi import HTTPException

    principal = require_principal(authorization, "serving:fleet-policy", required_role="operator")
    try:
        req.validate_thresholds()
        targets = list(dict.fromkeys(normalize_target(t) for t in req.targets))
        for target in targets:
            validate_allowed_target(target)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    policy = {"b_on": req.b_on, "b_off": req.b_off, "prefix_chars": req.prefix_chars}
    reason = "Remote router policy writes are disabled until authenticated approval, canary, verification, and rollback controls are available."
    for target in targets:
        log_simulation_run(
            module="router_fleet_policy_denied", hardware_id=target,
            request_obj={"target": target, "policy": policy},
            summary_obj={"ok": False, "write_attempted": False, "reason": reason},
            passed_kill=False,
            owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
        )
    raise HTTPException(status_code=503, detail=reason)


class GovernedRolloutRequest(BaseModel):
    targets: list[str] = Field(min_length=1, max_length=16)
    b_on: int = Field(ge=0, le=10000)
    b_off: int = Field(ge=1, le=10000)
    prefix_chars: int = Field(default=512, ge=1, le=16384)
    approval_ref: str = Field(min_length=8, max_length=200)
    rollback_ref: str = Field(min_length=8, max_length=200)
    kill_max_avg_latency_ms: float = Field(default=250.0, gt=0.0, le=60000.0)


class FleetRollbackRequest(BaseModel):
    targets: list[str] = Field(min_length=1, max_length=16)
    b_on: int = Field(ge=0, le=10000)
    b_off: int = Field(ge=1, le=10000)
    prefix_chars: int = Field(default=512, ge=1, le=16384)
    rollback_ref: str = Field(min_length=8, max_length=200)


@router.post("/fleet/governed-rollout")
async def governed_fleet_rollout(
    req: GovernedRolloutRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    """Approval-gated live router policy rollout with automatic pre-change snapshot, canary verification, and auto-rollback."""
    import httpx
    from app.services.router_fleet import TIMEOUT, governed_rollout_target

    principal = require_principal(authorization, "serving:fleet:rollout", required_role="operator")
    try:
        validate_policy(req.b_on, req.b_off, req.prefix_chars)
        targets = [normalize_target(t) for t in req.targets]
        for t in targets:
            validate_allowed_target(t)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
        results = [
            await governed_rollout_target(
                client,
                t,
                low=req.b_on,
                high=req.b_off,
                prefix_chars=req.prefix_chars,
                approval_ref=req.approval_ref,
                rollback_ref=req.rollback_ref,
                kill_max_avg_latency_ms=req.kill_max_avg_latency_ms,
            )
            for t in targets
        ]

    for res in results:
        res["run_id"] = log_simulation_run(
            module="governed_fleet_rollout",
            hardware_id=res["target"],
            request_obj={
                "target": res["target"],
                "b_on": req.b_on,
                "b_off": req.b_off,
                "prefix_chars": req.prefix_chars,
                "approval_ref": req.approval_ref,
                "rollback_ref": req.rollback_ref,
                "kill_max_avg_latency_ms": req.kill_max_avg_latency_ms,
            },
            summary_obj={
                "outcome": res["outcome"],
                "rollback_snapshot": res.get("rollback_snapshot"),
                "canary": res.get("canary"),
                "receipt_sha256": res.get("receipt_sha256"),
            },
            passed_kill=res["outcome"] == "canary_passed",
            owner_tenant_id=principal.tenant_id,
            created_by_subject=principal.subject,
        )

    return {
        "telemetry_mode": "live_router_http",
        "claims_allowed": False,
        "all_passed": all(r["outcome"] == "canary_passed" for r in results),
        "any_auto_rolled_back": any(r["outcome"] == "auto_rolled_back" for r in results),
        "targets": results,
    }


@router.post("/fleet/rollback")
async def rollback_fleet_policy(
    req: FleetRollbackRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    """Explicit operator-triggered rollback of live router targets to a pinned policy snapshot."""
    import httpx
    from app.services.router_fleet import TIMEOUT, rollback_target

    principal = require_principal(authorization, "serving:fleet:rollout", required_role="operator")
    try:
        validate_policy(req.b_on, req.b_off, req.prefix_chars)
        targets = [normalize_target(t) for t in req.targets]
        for t in targets:
            validate_allowed_target(t)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
        results = [
            await rollback_target(
                client,
                t,
                low=req.b_on,
                high=req.b_off,
                prefix_chars=req.prefix_chars,
                rollback_ref=req.rollback_ref,
            )
            for t in targets
        ]

    for res in results:
        res["run_id"] = log_simulation_run(
            module="governed_fleet_rollback",
            hardware_id=res["target"],
            request_obj={"target": res["target"], "b_on": req.b_on, "b_off": req.b_off, "prefix_chars": req.prefix_chars, "rollback_ref": req.rollback_ref},
            summary_obj={"outcome": res["outcome"], "ok": res["ok"]},
            passed_kill=res["ok"],
            owner_tenant_id=principal.tenant_id,
            created_by_subject=principal.subject,
        )

    return {
        "telemetry_mode": "live_router_http",
        "claims_allowed": False,
        "all_rolled_back": all(r["ok"] for r in results),
        "targets": results,
    }


@router.get("/stream")
async def stream_serving(
    hardware_id: str = "h100_sxm_80gb",
    workload_profile: str = "mixed_chat_and_coding_agents",
    max_ticks: int = Query(default=12, ge=1, le=48),
) -> StreamingResponse:
    if hardware_id not in HARDWARE_CATALOG:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown hardware_id '{hardware_id}'. Supported: {', '.join(sorted(HARDWARE_CATALOG))}",
        )
    sim = run_serving_simulation(hardware_id=hardware_id, workload_profile=workload_profile)
    events_by_ts: dict[int, list[dict]] = {}
    for ev in sim["events"]:
        events_by_ts.setdefault(ev["ts_offset_s"], []).append(ev)

    async def event_gen() -> AsyncGenerator[str, None]:
        for tick in sim["ticks"][:max_ticks]:
            yield f"event: tick\ndata: {json.dumps(tick)}\n\n"
            for ev in events_by_ts.get(tick["ts_offset_s"], []):
                yield f"event: regime_switch\ndata: {json.dumps(ev)}\n\n"
            await asyncio.sleep(0.18)
        yield f"event: done\ndata: {json.dumps(sim['summary'])}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.post("/run-live-router-bench")
async def run_live_router_bench(authorization: str | None = Header(default=None)) -> dict:
    """Execute real roofline-router OpenAI reverse proxy diurnal benchmark and parse its live Prometheus /metrics."""
    principal = require_principal(authorization, "serving:bench", required_role="operator")
    import sys
    from app.config import BACKEND_ROOT
    from app.services.live_adapter import parse_prometheus_text

    router_pkg = BACKEND_ROOT.parent / "router"
    if str(router_pkg) not in sys.path:
        sys.path.insert(0, str(router_pkg))

    from roofline_router.benchmark import run_benchmark

    report = await run_benchmark()
    prom_text = report.prometheus_metrics
    parsed_prom = parse_prometheus_text(prom_text)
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
        module="live_router_bench",
        hardware_id="in_process_openai_proxy",
        request_obj={"workers": 2, "mode": "diurnal_async_proxy"},
        summary_obj=summary,
        passed_kill=summary["prefix_hit_rate_pct"] >= 80.0 and summary["speculation_toggles"] >= 1,
        owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
    )
    return {
        "telemetry_mode": "live_router_in_process_proxy",
        "claims_allowed": False,
        "run_id": run_id,
        "summary": summary,
        "parsed_prometheus": parsed_prom,
        "prometheus_metrics": prom_text,
    }
