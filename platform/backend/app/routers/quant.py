"""QuantOps & Sparsity compiler router (/api/v1/quant/*)."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.db import log_quant_recipe
from app.physics.compression import compare_sparsity, evaluate_quant_recipes
from app.physics.tensor_profiler import profile_real_tensors

router = APIRouter(prefix="/api/v1/quant", tags=["quant"])


class QuantCompileRequest(BaseModel):
    model_family: str = "llm_70b"
    modality: str = "llm"
    outlier_magnitude_x: float = Field(default=50.0, ge=1.0, le=200.0)
    target_hardware: str = "b200_192gb"
    target_bits: int = Field(default=4, ge=2, le=8)
    alpha: float = Field(default=0.5, ge=0.0, le=1.0)
    max_task_accuracy_drop_pct: float = Field(default=1.0, ge=0.1, le=10.0)


class TensorProfileRequest(BaseModel):
    architecture: str = "transformer_block"
    outlier_magnitude_x: float = Field(default=50.0, ge=1.0, le=200.0)
    target_bits: int = Field(default=4, ge=2, le=8)
    alpha: float = Field(default=0.5, ge=0.0, le=1.0)
    group_size: int = Field(default=16, ge=4, le=64)


@router.post("/compile")
def compile_quant(req: QuantCompileRequest) -> dict:
    res = evaluate_quant_recipes(
        model_family=req.model_family,
        modality=req.modality,
        outlier_magnitude_x=req.outlier_magnitude_x,
        target_bits=req.target_bits,
        alpha=req.alpha,
        max_task_drop_pct=req.max_task_accuracy_drop_pct,
    )
    sparsity = compare_sparsity(matrix_dim=4096, sparsity=0.5)
    w = res["winner"]
    log_quant_recipe(req.model_family, w["method"], w["mse_reduction_x"], w["eval_gate"], w["kernel_config"])
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "target_hardware": req.target_hardware,
        **res,
        "sparsity_comparison": sparsity,
    }


@router.post("/profile-tensors")
def profile_tensors(req: TensorProfileRequest) -> dict:
    return profile_real_tensors(
        architecture=req.architecture,
        outlier_magnitude_x=req.outlier_magnitude_x,
        target_bits=req.target_bits,
        alpha=req.alpha,
        group_size=req.group_size,
    )
