#!/usr/bin/env python3
"""Lab 12: Production Serving (Disaggregated PD), Gradient Compression (PowerSGD / 1-Bit / DGC) & Laptop 4-bit LLM Decode (Zero-GPU)."""
from __future__ import annotations


def simulate() -> dict:
    # 1. Gradient Compression on a 4096 x 4096 linear layer (FP32 = 4 bytes/param)
    n, m = 4096, 4096
    fp32_bytes = n * m * 4
    # PowerSGD rank r = 4 (two FP16/FP32 factors P: n x r, Q: m x r; using FP32 factors here)
    rank = 4
    powersgd_bytes = (n * rank + m * rank) * 4
    powersgd_compression_x = round(fp32_bytes / powersgd_bytes, 1)

    # 1-Bit SGD / 1-Bit Adam: 1 bit per gradient + FP32 column-wise scale (m scales)
    one_bit_bytes = (n * m) // 8 + m * 4
    one_bit_compression_x = round(fp32_bytes / one_bit_bytes, 1)

    # 2. WAN Delayed Gradient Averaging (DGA) latency hiding (120 ms RTT, 30 ms compute/step)
    t_comp_ms = 30.0
    t_wan_rtt_ms = 120.0
    sync_step_ms = t_comp_ms + t_wan_rtt_ms
    delay_d = 4  # D * 30ms = 120ms hides full RTT
    dga_step_ms = max(t_comp_ms, t_wan_rtt_ms / delay_d)
    dga_speedup_x = round(sync_step_ms / dga_step_ms, 2)

    # 3. Laptop 8B LLM Decode Roofline (200 GB/s unified memory, 2K context KV = 0.25 GB)
    params_b = 8.0
    bw_gb_s = 200.0
    kv_gb = 0.25
    fp16_weights_gb = params_b * 2.0  # 16.0 GB
    int4_weights_gb = params_b * 0.5 + 0.25  # 4.0 GB weights + ~0.25 GB group scales
    laptop_fp16_tok_s = round(bw_gb_s / (fp16_weights_gb + kv_gb), 2)
    laptop_int4_tok_s = round(bw_gb_s / (int4_weights_gb + kv_gb), 2)
    laptop_int4_speedup_x = round(laptop_int4_tok_s / laptop_fp16_tok_s, 2)

    # 4. Disaggregated Prefill-Decode (PD) TPOT SLA isolation (100 ms prefill arrivals at 2 req/s)
    tpot_base_ms = 20.0
    tpot_colocated_ms = round(tpot_base_ms + 0.35 * 100.0, 1)  # 55.0 ms with prefill interference
    tpot_disaggregated_ms = round(tpot_base_ms + 2.0, 1)  # 22.0 ms isolated decode lane + minor KV overhead

    return {
        "lab_id": "lab12_production_serving_and_distributed_training_ii",
        "topic": "Production Serving (Disaggregated PD), Gradient Compression (PowerSGD / 1-Bit / DGA) & Laptop 4-Bit LLM Decode",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "powersgd_rank4_4096sq_compression_x": powersgd_compression_x,
            "one_bit_grad_compression_x": one_bit_compression_x,
            "dga_wan_120ms_d4_speedup_x": dga_speedup_x,
            "laptop_8b_200gbs_fp16_tok_s": laptop_fp16_tok_s,
            "laptop_8b_200gbs_int4_tok_s": laptop_int4_tok_s,
            "laptop_int4_decode_speedup_x": laptop_int4_speedup_x,
            "tpot_colocated_ms": tpot_colocated_ms,
            "tpot_disaggregated_ms": tpot_disaggregated_ms,
        },
        "takeaway": (
            f"PowerSGD (rank-4 on 4096x4096) cuts gradient traffic {powersgd_compression_x}x and 1-Bit cuts it {one_bit_compression_x}x; "
            f"DGA (D=4) hides a 120ms WAN stall for a {dga_speedup_x}x speedup; disaggregated PD cuts TPOT from {tpot_colocated_ms}ms to {tpot_disaggregated_ms}ms; "
            f"and 4-bit weights lift 8B laptop decode on 200 GB/s unified RAM from {laptop_fp16_tok_s} to {laptop_int4_tok_s} tok/s ({laptop_int4_speedup_x}x)."
        ),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
