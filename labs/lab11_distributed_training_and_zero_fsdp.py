#!/usr/bin/env python3
"""Lab 11: 3D Distributed Training — Ring vs Parameter Server, ZeRO-1/2/3 & Pipeline Bubbles (Zero-GPU)."""
from __future__ import annotations


def simulate() -> dict:
    # 70B parameter model across N=64 GPUs
    params_b = 70.0
    n_gpus = 64
    dp_mem_gb = 16.0 * params_b
    zero1_mem_gb = 4.0 * params_b + (12.0 * params_b) / n_gpus
    zero2_mem_gb = 2.0 * params_b + (14.0 * params_b) / n_gpus
    zero3_mem_gb = (16.0 * params_b) / n_gpus

    # Parameter Server vs Ring All-Reduce bandwidth volume ratio (in multiples of message size M)
    ps_vol = 2.0 * n_gpus
    ring_vol = 2.0 * (n_gpus - 1) / n_gpus
    ring_bw_advantage_x = round(ps_vol / ring_vol, 2)

    # Pipeline stages p=8, microbatches m=4 vs m=48
    p = 8
    bubble_m4 = round(100.0 * (p - 1) / (4 + p - 1), 2)
    bubble_m48 = round(100.0 * (p - 1) / (48 + p - 1), 2)
    return {
        "lab_id": "lab11_distributed_training_and_zero_fsdp",
        "topic": "3D Distributed Training (DP/TP/PP/SP), Collective Comm & ZeRO/FSDP",
        "fundamental_limit": "feedback_or_delay",
        "metrics": {
            "dp_unsharded_70b_mem_gb": round(dp_mem_gb, 1),
            "zero1_64gpu_mem_gb": round(zero1_mem_gb, 1),
            "zero2_64gpu_mem_gb": round(zero2_mem_gb, 1),
            "zero3_fsdp_64gpu_mem_gb": round(zero3_mem_gb, 1),
            "ring_vs_param_server_bw_advantage_x": ring_bw_advantage_x,
            "pipeline_p8_m4_bubble_pct": bubble_m4,
            "pipeline_p8_m48_bubble_pct": bubble_m48,
        },
        "takeaway": f"Across 64 GPUs on a 70B model, ZeRO-3/FSDP shrinks per-GPU state 64x ({round(dp_mem_gb,1)} GB -> {round(zero3_mem_gb,1)} GB), Ring All-Reduce avoids a {ring_bw_advantage_x}x central-server bottleneck, and m=48 cuts p=8 pipeline bubbles to {bubble_m48}%.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
