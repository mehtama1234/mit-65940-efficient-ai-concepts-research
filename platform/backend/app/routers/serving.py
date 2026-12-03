"""Serving Plane & Regime Controller router (REST + 5 Hz SSE stream)."""
from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.db import log_simulation_run
from app.physics.roofline import compute_roofline, flash_attention_traffic
from app.services.live_adapter import LiveMetricsAdapter
from app.services.regime_controller import run_serving_simulation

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


@router.post("/simulate")
def simulate_serving(req: ServingSimRequest) -> dict:
    res = run_serving_simulation(**req.model_dump())
    run_id = log_simulation_run(
        module="serving",
        hardware_id=req.hardware_id,
        request_obj=req.model_dump(),
        summary_obj=res["summary"],
        passed_kill=res["summary"]["kill_criterion_passed"],
        events=res["events"],
    )
    res["run_id"] = run_id
    return res


@router.get("/roofline")
def get_roofline_curve(hardware_id: str = "h100_sxm_80gb", hidden_dim: int = 4096, seq_len: int = 4096) -> dict:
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


@router.get("/stream")
async def stream_serving(
    hardware_id: str = "h100_sxm_80gb",
    workload_profile: str = "mixed_chat_and_coding_agents",
    max_ticks: int = 12,
) -> StreamingResponse:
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
async def run_live_router_bench() -> dict:
    """Execute real roofline-router OpenAI reverse proxy diurnal benchmark and parse its live Prometheus /metrics."""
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
    )
    return {
        "telemetry_mode": "live_router_in_process_proxy",
        "claims_allowed": False,
        "run_id": run_id,
        "summary": summary,
        "parsed_prometheus": parsed_prom,
        "prometheus_metrics": prom_text,
    }
