"""3D Distributed Training (DP/TP/PP), ZeRO/FSDP, Ring All-Reduce, and QLoRA memory solvers (Labs 06, 08, 11)."""
from __future__ import annotations


def plan_cluster(
    mode: str = "pretrain",
    model_params_b: float = 70.0,
    num_gpus: int = 64,
    gpus_per_node: int = 8,
    gpu_hbm_gb: float = 80.0,
    intra_node_bw_gbps: float = 900.0,
    inter_node_bw_gbps: float = 50.0,
    microbatches: int = 48,
    precision: str = "block_fp8",
) -> dict:
    if mode == "posttrain":
        full_ft_gb = round(model_params_b * 16.0, 1)
        lora_gb = round(model_params_b * 2.0 + (model_params_b * 0.005) * 16.0, 1)
        qlora_gb = round(model_params_b * 0.55 + (model_params_b * 0.005) * 16.0, 1)
        return {
            "mode": "posttrain",
            "model_params_b": model_params_b,
            "gpu_hbm_gb": gpu_hbm_gb,
            "full_finetune_gb": full_ft_gb,
            "lora_fp16_gb": lora_gb,
            "qlora_4bit_gb": qlora_gb,
            "qlora_reduction_x": round(full_ft_gb / max(qlora_gb, 0.1), 2),
            "fits_single_gpu_qlora": qlora_gb < gpu_hbm_gb,
            "recommended_recipe": "QLoRA (4-bit NF4 base + rank-16 BF16 adapters)" if qlora_gb < gpu_hbm_gb else "Multi-GPU FSDP + LoRA",
        }

    # Pretrain 3D parallelism placement: keep TP strictly inside intra-node NVLink!
    tp = min(gpus_per_node, num_gpus) if model_params_b >= 30 else min(4, gpus_per_node, num_gpus)
    rem = max(1, num_gpus // tp)
    pp = min(8, rem) if model_params_b >= 30 and rem >= 2 else 1
    dp = max(1, rem // pp)
    zero_stage = 3 if (16.0 * model_params_b) / (tp * pp * dp) < gpu_hbm_gb * 0.7 else 3

    prec_mult = 0.65 if precision == "block_fp8" else (0.45 if precision == "nvfp4" else 1.0)
    unsharded_gb = 16.0 * model_params_b
    zero3_per_gpu_gb = (16.0 * model_params_b) / max(num_gpus, 1)
    active_hbm_gb = zero3_per_gpu_gb * prec_mult + 12.0  # + activation checkpoint buffer
    bubble_pct = round(100.0 * (pp - 1) / (microbatches + pp - 1), 2) if pp > 1 else 0.0
    ring_vs_ps_x = round((2.0 * num_gpus) / max(2.0 * (num_gpus - 1) / max(num_gpus, 1), 1e-6), 2) if num_gpus > 1 else 1.0

    return {
        "mode": "pretrain",
        "model_params_b": model_params_b,
        "num_gpus": num_gpus,
        "gpus_per_node": gpus_per_node,
        "precision": precision,
        "dp": dp,
        "tp": tp,
        "pp": pp,
        "zero_stage": zero_stage,
        "collective": "Ring All-Reduce (intra-node NVLink TP + inter-node PP/FSDP)",
        "unsharded_state_gb": round(unsharded_gb, 1),
        "zero3_state_per_gpu_gb": round(zero3_per_gpu_gb, 1),
        "estimated_hbm_per_gpu_gb": round(active_hbm_gb, 1),
        "fits_hbm": active_hbm_gb <= gpu_hbm_gb,
        "pipeline_bubble_pct": bubble_pct,
        "ring_vs_param_server_bw_advantage_x": ring_vs_ps_x,
        "interconnect_ratio": round(intra_node_bw_gbps / max(inter_node_bw_gbps, 1.0), 1),
    }
