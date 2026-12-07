"""QuantOps & Sparsity compiler router (/api/v1/quant/*)."""
from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.db import log_quant_recipe, log_simulation_run, query_planner_history
from app.physics.compression import compare_sparsity, evaluate_quant_recipes
from app.physics.tensor_profiler import profile_real_tensors
from app.services.uploaded_tensor_profiler import MAX_FILE_BYTES, profile_uploaded_safetensors
from app.services.identity import require_principal

router = APIRouter(prefix="/api/v1/quant", tags=["quant"])


@router.get("/recipes")
def list_quant_recipes(
    limit: int = Query(default=25, ge=1, le=100),
    before_id: int | None = Query(default=None, ge=1),
    authorization: str | None = Header(default=None),
) -> dict:
    principal = require_principal(authorization, "quant:read", required_role="operator")
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        **query_planner_history("quant_recipes", owner_tenant_id=principal.tenant_id, limit=limit, before_id=before_id),
    }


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
def compile_quant(req: QuantCompileRequest, authorization: str | None = Header(default=None)) -> dict:
    principal = require_principal(authorization, "quant:compile", required_role="operator")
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
    log_quant_recipe(
        req.model_family, w["method"], w["mse_reduction_x"], w["eval_gate"], w["kernel_config"],
        owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
    )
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


@router.post("/profile-safetensors")
async def profile_safetensors(
    request: Request,
    filename: str = Query(min_length=1, max_length=255),
    activation_tensor_name: str = Query(min_length=1, max_length=128),
    weight_tensor_name: str = Query(min_length=1, max_length=128),
    alpha: float = Query(default=0.5, ge=0.0, le=1.0),
    target_bits: int = Query(default=4, ge=2, le=8),
    svd_rank: int = Query(default=8, ge=1, le=16),
) -> dict:
    """Profile activation samples and matching weights from a raw Safetensors upload."""
    upload = bytearray()
    async for chunk in request.stream():
        if len(upload) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(status_code=413, detail=f"upload exceeds {MAX_FILE_BYTES} bytes")
        upload.extend(chunk)
    safe_filename = filename.replace("\\", "/").split("/")[-1]
    if not safe_filename.endswith(".safetensors"):
        raise HTTPException(status_code=415, detail="only .safetensors uploads are accepted; pickle-based files are not loaded")
    try:
        result = profile_uploaded_safetensors(
            bytes(upload), activation_tensor_name=activation_tensor_name,
            weight_tensor_name=weight_tensor_name, alpha=alpha, target_bits=target_bits, svd_rank=svd_rank,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result["source_name"] = safe_filename
    run_id = log_simulation_run(
        module="uploaded_tensor_profile", hardware_id="uploaded_tensor",
        request_obj={"source_name": safe_filename, "source_sha256": result["source_sha256"],
                     "activation_tensor_name": activation_tensor_name, "weight_tensor_name": weight_tensor_name,
                     "alpha": alpha, "target_bits": target_bits, "svd_rank": svd_rank},
        summary_obj=result, passed_kill=True,
    )
    return {**result, "run_id": run_id}
