"""Cluster & Post-Training Autopilot router (/api/v1/cluster/*)."""
from __future__ import annotations

from fastapi import APIRouter, Header, Query
from pydantic import BaseModel, Field

from app.db import log_cluster_plan, query_planner_history
from app.physics.cluster import plan_cluster
from app.services.identity import require_principal

router = APIRouter(prefix="/api/v1/cluster", tags=["cluster"])


@router.get("/plans")
def list_cluster_plans(
    limit: int = Query(default=25, ge=1, le=100),
    before_id: int | None = Query(default=None, ge=1),
    authorization: str | None = Header(default=None),
) -> dict:
    principal = require_principal(authorization, "cluster:read", required_role="operator")
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        **query_planner_history("cluster_plans", owner_tenant_id=principal.tenant_id, limit=limit, before_id=before_id),
    }


class ClusterPlanRequest(BaseModel):
    mode: str = "pretrain"
    model_params_b: float = Field(default=70.0, ge=1.0, le=1000.0)
    num_gpus: int = Field(default=64, ge=1, le=2048)
    gpus_per_node: int = Field(default=8, ge=1, le=16)
    gpu_hbm_gb: float = Field(default=80.0, ge=16.0, le=256.0)
    intra_node_bw_gbps: float = Field(default=900.0, ge=50.0, le=3600.0)
    inter_node_bw_gbps: float = Field(default=50.0, ge=10.0, le=800.0)
    microbatches: int = Field(default=48, ge=4, le=256)
    precision: str = "block_fp8"


@router.post("/plan")
def create_cluster_plan(req: ClusterPlanRequest, authorization: str | None = Header(default=None)) -> dict:
    principal = require_principal(authorization, "cluster:plan", required_role="operator")
    res = plan_cluster(**req.model_dump())
    if res["mode"] == "pretrain":
        log_cluster_plan(
            req.model_params_b,
            req.num_gpus,
            res["dp"],
            res["tp"],
            res["pp"],
            res["zero_stage"],
            res["pipeline_bubble_pct"],
            res["estimated_hbm_per_gpu_gb"],
            owner_tenant_id=principal.tenant_id,
            created_by_subject=principal.subject,
        )
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        **res,
    }
