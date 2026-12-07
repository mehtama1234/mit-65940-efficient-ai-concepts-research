"""Knowledge Graph & Runs history router (/api/v1/knowledge/*, /api/v1/runs)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import HARDWARE_CATALOG
from app.db import log_simulation_run, recent_runs
from app.services.frontier_bridge import compile_cross_domain_missions, load_frontier_signals
from app.services.knowledge_service import load_knowledge_graph

router = APIRouter(prefix="/api/v1", tags=["knowledge"])


class CrossDomainMissionRequest(BaseModel):
    signal_slugs: list[str] = Field(min_length=2, max_length=6)


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "rooflineos-backend", "telemetry_mode": "simulated_physics_kernel"}


@router.get("/hardware")
def list_hardware() -> dict:
    return {"hardware": list(HARDWARE_CATALOG.values())}


@router.get("/knowledge/graph")
def knowledge_graph() -> dict:
    return load_knowledge_graph()


@router.get("/knowledge/frontier-signals")
def frontier_signals() -> dict:
    return load_frontier_signals()


@router.post("/knowledge/cross-domain-missions")
def cross_domain_missions(req: CrossDomainMissionRequest) -> dict:
    try:
        result = compile_cross_domain_missions(req.signal_slugs)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    summary = {key: result[key] for key in ("telemetry_mode", "research_source_mode", "synthesis_method",
                                               "source_signals", "candidates", "unresolved_slugs")}
    run_id = log_simulation_run(
        module="cross_domain_mission_compile", hardware_id="multi_candidate",
        request_obj={"signal_slugs": req.signal_slugs}, summary_obj=summary,
        passed_kill=all(candidate["verdict"] == "SIMULATED_FEASIBLE" for candidate in result["candidates"]),
    )
    return {**result, "run_id": run_id}


@router.get("/runs")
def list_runs(limit: int = 20) -> dict:
    return {"runs": recent_runs(limit=limit)}
