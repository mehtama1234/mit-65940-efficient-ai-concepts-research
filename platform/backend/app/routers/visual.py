"""FastGen visual and video generation compiler router (/api/v1/visual/*)."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.physics.visual import plan_visual_generation

router = APIRouter(prefix="/api/v1/visual", tags=["visual"])


class VisualPlanRequest(BaseModel):
    resolution: int = Field(default=1024, ge=256, le=4096)
    dcae_factor: int = Field(default=32, ge=8, le=64)
    attention_mode: str = "sana_linear"
    video_frames: int = Field(default=1, ge=1, le=128)
    model_params_b: float = Field(default=1.6, ge=0.3, le=30.0)
    enable_svdquant_w4a4: bool = True
    generation_paradigm: str = "diffusion_dit"
    denoise_steps: int = Field(default=20, ge=4, le=100)
    target_vram_gb: float = Field(default=16.0, ge=4.0, le=192.0)


@router.post("/plan")
def plan_visual(req: VisualPlanRequest) -> dict:
    return plan_visual_generation(**req.model_dump())
