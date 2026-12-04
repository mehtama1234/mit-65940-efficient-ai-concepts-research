"""Edge & Robotics TinyForge router (/api/v1/edge/*)."""
from __future__ import annotations

from fastapi import APIRouter, Header, Query
from pydantic import BaseModel, Field

from app.db import log_edge_build, query_planner_history
from app.physics.edge import solve_edge_deployment
from app.services.identity import require_principal

router = APIRouter(prefix="/api/v1/edge", tags=["edge"])


@router.get("/builds")
def list_edge_builds(
    limit: int = Query(default=25, ge=1, le=100),
    before_id: int | None = Query(default=None, ge=1),
    authorization: str | None = Header(default=None),
) -> dict:
    principal = require_principal(authorization, "edge:read", required_role="operator")
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        **query_planner_history("edge_builds", owner_tenant_id=principal.tenant_id, limit=limit, before_id=before_id),
    }


class EdgeSynthRequest(BaseModel):
    flash_budget_kb: float = Field(default=1024.0, ge=64.0, le=16384.0)
    sram_budget_kb: float = Field(default=256.0, ge=32.0, le=4096.0)
    latency_budget_ms: float = Field(default=50.0, ge=5.0, le=1000.0)
    input_resolution: int = Field(default=224, ge=64, le=512)
    num_target_devices: int = Field(default=20, ge=1, le=200)
    enable_patch_inference: bool = True
    enable_tinyengine_inplace: bool = True


@router.post("/synthesize")
def synthesize_edge(req: EdgeSynthRequest, authorization: str | None = Header(default=None)) -> dict:
    principal = require_principal(authorization, "edge:plan", required_role="operator")
    res = solve_edge_deployment(**req.model_dump())
    log_edge_build(
        req.sram_budget_kb,
        res["optimized_peak_sram_kb"],
        res["patch_grid"],
        res["fits_sram"],
        {"waterfall": res["waterfall"], "tinyengine": res["tinyengine_codegen"]},
        owner_tenant_id=principal.tenant_id,
        created_by_subject=principal.subject,
    )
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        **res,
    }
