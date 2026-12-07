"""Production Acceptance Preflight router (/api/v1/preflight/*)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import log_simulation_run
from app.services.production_preflight import SUPPORTED_FAMILIES, evaluate_production_preflight

router = APIRouter(prefix="/api/v1/preflight", tags=["preflight"])


class PreflightRequest(BaseModel):
    family: str = Field(default="serving", min_length=2, max_length=32)
    target_ref: str = Field(default="", max_length=300)
    workload_ref: str = Field(default="", max_length=300)
    artifact_ref: str = Field(default="", max_length=300)
    device_ref: str = Field(default="", max_length=300)
    rubric_ref: str = Field(default="", max_length=300)
    operator_principal: str = Field(default="", max_length=160)
    reviewer_principal: str = Field(default="", max_length=160)
    rollback_ref: str = Field(default="", max_length=300)


@router.get("/families")
def list_preflight_families() -> dict:
    return {
        "telemetry_mode": "environment_preflight_audit",
        "claims_allowed": False,
        "families": list(SUPPORTED_FAMILIES.values()),
    }


@router.post("/evaluate")
def evaluate_preflight_endpoint(req: PreflightRequest) -> dict:
    try:
        receipt = evaluate_production_preflight(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    run_id = log_simulation_run(
        module="production_preflight",
        hardware_id=req.device_ref.strip() or f"preflight:{req.family}",
        request_obj=req.model_dump(),
        summary_obj={
            "family": receipt["family"],
            "overall_status": receipt["overall_status"],
            "passed_count": receipt["passed_count"],
            "failed_count": receipt["failed_count"],
            "receipt_sha256": receipt["receipt_sha256"],
        },
        passed_kill=receipt["overall_status"] == "READY_FOR_EXTERNAL_ACCEPTANCE_RUN",
    )
    receipt["run_id"] = run_id
    return receipt
