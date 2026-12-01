#!/usr/bin/env python3
"""Lab 01: Roofline Arithmetic Intensity & IO-Aware GPU Execution (Zero-GPU deterministic simulator)."""
from __future__ import annotations


def simulate() -> dict:
    peak_tflops = 989.0
    hbm_bw_tb_s = 3.35
    ridge = (peak_tflops * 1e12) / (hbm_bw_tb_s * 1e12)
    h = 4096
    bpe = 2  # FP16

    def eval_batch(batch: int) -> dict:
        flops = 2.0 * batch * h * h
        mem_bytes = bpe * (batch * h + h * h + batch * h)
        ai = flops / mem_bytes
        achieved = min(peak_tflops, ai * hbm_bw_tb_s)
        return {
            "batch_tokens": batch,
            "arithmetic_intensity_flops_per_byte": round(ai, 2),
            "achieved_tflops": round(achieved, 2),
            "compute_utilization_pct": round(100.0 * achieved / peak_tflops, 2),
        }

    b1 = eval_batch(1)
    b512 = eval_batch(512)
    # FlashAttention vs Naive HBM bytes for seq=4096, head_dim=128, FP16
    seq, d = 4096, 128
    naive_hbm_mb = round((bpe * (3 * seq * d + 2 * seq * seq + seq * d)) / (1024 * 1024), 2)
    flash_hbm_mb = round((bpe * (4 * seq * d)) / (1024 * 1024), 2)
    return {
        "lab_id": "lab01_roofline_io_aware_gpu_execution",
        "topic": "Hardware Roofline, IO-Aware GPU Execution & TinyEngine Codegen",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "ridge_point_flops_per_byte": round(ridge, 2),
            "decode_b1_utilization_pct": b1["compute_utilization_pct"],
            "prefill_b512_utilization_pct": b512["compute_utilization_pct"],
            "naive_attention_hbm_mb_seq4096": naive_hbm_mb,
            "flash_attention_hbm_mb_seq4096": flash_hbm_mb,
            "flash_hbm_traffic_reduction_x": round(naive_hbm_mb / flash_hbm_mb, 2),
        },
        "takeaway": f"At B=1 decode, Tensor Core utilization sits at {b1['compute_utilization_pct']}% (memory-bound), while SRAM-tiled FlashAttention cuts HBM traffic {round(naive_hbm_mb / flash_hbm_mb, 1)}x at seq=4096.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
