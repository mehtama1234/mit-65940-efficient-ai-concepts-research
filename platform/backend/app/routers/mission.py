"""Unified Mission Compiler router (/api/v1/mission/*)."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.db import log_simulation_run
from app.services.mission_compiler import MISSION_PRESETS, compile_mission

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
