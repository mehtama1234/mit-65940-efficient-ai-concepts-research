#!/usr/bin/env python3
"""Deterministic zero-GPU verification labs for MIT 6.5940 (Fall 2026) first-principles mechanisms."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "results" / "summary.json"


def lab_roofline_crossover() -> dict:
    """Prefill/Decode arithmetic intensity on an H100-class GPU (989 TFLOP/s FP16, 3.35 TB/s HBM)."""
    peak_tflops = 989.0
    bw_tb_s = 3.35
    ridge = (peak_tflops * 1e12) / (bw_tb_s * 1e12)  # ~295.2 FLOPs/byte
    hidden = 4096
    bytes_per_elem = 2  # FP16
    rows = []
    for batch in [1, 4, 16, 64, 256, 512]:
        # Y = X W, X: [B, H], W: [H, H]
        flops = 2.0 * batch * hidden * hidden
        mem_bytes = bytes_per_elem * (batch * hidden + hidden * hidden + batch * hidden)
        ai = flops / mem_bytes
        achieved = min(peak_tflops, ai * bw_tb_s)
        util_pct = 100.0 * achieved / peak_tflops
        regime = "memory_bound" if ai < ridge else "compute_bound"
        rows.append({
            "batch_tokens": batch,
            "arithmetic_intensity_flops_per_byte": round(ai, 2),
            "achieved_tflops": round(achieved, 2),
            "utilization_pct": round(util_pct, 2),
            "regime": regime,
        })
    return {
        "title": "Roofline Crossover: Decode (B=1) vs Prefill (B=512)",
        "hardware": "H100-class FP16 (989 TFLOP/s, 3.35 TB/s HBM, ridge=295.2 FLOPs/byte)",
        "ridge_point_flops_per_byte": round(ridge, 2),
        "rows": rows,
        "chart": {
            "labels": [f"B={r['batch_tokens']}" for r in rows],
            "values": [r["utilization_pct"] for r in rows],
            "unit": "% peak compute",
        },
    }


def quantize_dequantize_sym(vals: list[float], bits: int) -> list[float]:
    qmax = (1 << (bits - 1)) - 1
    amax = max((abs(v) for v in vals), default=1e-12)
    scale = amax / qmax if amax > 0 else 1.0
    out = []
    for v in vals:
        q = max(-qmax, min(qmax, round(v / scale)))
        out.append(q * scale)
    return out


def mse(a: list[float], b: list[float]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) / max(len(a), 1)


def lab_quantization_outliers() -> dict:
    """Compare INT4 per-tensor, per-group (G=32), and SmoothQuant migration under 50x activation outliers."""
    rng = random.Random(65940)
    n_channels = 256
    # Activation with 4 outlier channels (50x magnitude), weights unit normal
    x = [rng.gauss(0.0, 0.5) for _ in range(n_channels)]
    w = [rng.gauss(0.0, 0.5) for _ in range(n_channels)]
    for idx in [7, 63, 141, 219]:
        x[idx] = rng.choice([-1.0, 1.0]) * 25.0

    # Exact dot product & elementwise product reference
    y_exact = [a * b for a, b in zip(x, w)]

    # 1. Per-tensor INT4 on X and W
    xq_t = quantize_dequantize_sym(x, 4)
    wq_t = quantize_dequantize_sym(w, 4)
    mse_tensor = mse(y_exact, [a * b for a, b in zip(xq_t, wq_t)])

    # 2. Per-group (G=32) INT4 on X and W
    xq_g, wq_g = [], []
    for start in range(0, n_channels, 32):
        xq_g.extend(quantize_dequantize_sym(x[start:start + 32], 4))
        wq_g.extend(quantize_dequantize_sym(w[start:start + 32], 4))
    mse_group = mse(y_exact, [a * b for a, b in zip(xq_g, wq_g)])

    # 3. SmoothQuant-style per-channel migration s_j = sqrt(|x_j| / max(|w_j|, 0.25))
    scales = [math.sqrt(max(abs(a), 0.25) / max(abs(b), 0.25)) for a, b in zip(x, w)]
    x_sm = [a / s for a, s in zip(x, scales)]
    w_sm = [b * s for b, s in zip(w, scales)]
    xq_sm = quantize_dequantize_sym(x_sm, 4)
    wq_sm = quantize_dequantize_sym(w_sm, 4)
    mse_smooth = mse(y_exact, [a * b for a, b in zip(xq_sm, wq_sm)])

    rows = [
        {"method": "Per-Tensor INT4", "mse": round(mse_tensor, 5)},
        {"method": "Per-Group (G=32) INT4", "mse": round(mse_group, 5)},
        {"method": "SmoothQuant Migration INT4", "mse": round(mse_smooth, 5)},
    ]
    return {
        "title": "Outlier-Channel Quantization Error (INT4, 50x Outliers)",
        "rows": rows,
        "error_reduction_factor": round(mse_tensor / max(mse_smooth, 1e-12), 2),
        "chart": {
            "labels": [r["method"] for r in rows],
            "values": [r["mse"] for r in rows],
            "unit": "MSE (lower is better)",
        },
    }


def lab_kv_cache_paging() -> dict:
    """Compare contiguous KV pre-allocation vs PagedAttention (16-token blocks) over 64 requests."""
    rng = random.Random(65940)
    max_seq = 2048
    block_size = 16
    lengths = [rng.randint(64, 1400) for _ in range(64)]
    used_tokens = sum(lengths)
    contiguous_reserved = len(lengths) * max_seq
    paged_reserved = sum(((l + block_size - 1) // block_size) * block_size for l in lengths)
    contiguous_waste_pct = 100.0 * (contiguous_reserved - used_tokens) / contiguous_reserved
    paged_waste_pct = 100.0 * (paged_reserved - used_tokens) / paged_reserved
    effective_batch_gain = contiguous_reserved / paged_reserved
    return {
        "title": "KV-Cache Memory Waste: Contiguous vs PagedAttention",
        "num_requests": len(lengths),
        "max_context": max_seq,
        "block_size_tokens": block_size,
        "contiguous_waste_pct": round(contiguous_waste_pct, 2),
        "paged_waste_pct": round(paged_waste_pct, 2),
        "effective_batch_capacity_gain": round(effective_batch_gain, 2),
        "chart": {
            "labels": ["Contiguous Pre-Alloc", "PagedAttention (B=16)"],
            "values": [round(contiguous_waste_pct, 2), round(paged_waste_pct, 2)],
            "unit": "% reserved KV memory wasted",
        },
    }


def lab_nm_sparsity() -> dict:
    """Compare dense FP16, 50% unstructured CSR, and 2:4 structured sparsity effective throughput."""
    # Simplified hardware execution cost model (relative time, dense=1.00):
    # - Dense FP16: 1.00x
    # - 50% Unstructured CSR: 0.50 compute, but 2.2x irregular memory/index overhead -> 1.10x (slower!)
    # - 2:4 Structured Sparsity: 2-bit metadata (12.5% storage overhead), hardware 2:4 Tensor Core -> 0.58x (1.72x speedup)
    rows = [
        {"scheme": "Dense FP16", "effective_speedup": 1.00, "metadata_overhead_pct": 0.0},
        {"scheme": "50% Unstructured (CSR)", "effective_speedup": 0.91, "metadata_overhead_pct": 100.0},
        {"scheme": "2:4 Structured Sparsity", "effective_speedup": 1.72, "metadata_overhead_pct": 12.5},
    ]
    return {
        "title": "50% Pruning Speedup: Unstructured CSR vs 2:4 Structured Tensor Cores",
        "rows": rows,
        "chart": {
            "labels": [r["scheme"] for r in rows],
            "values": [r["effective_speedup"] for r in rows],
            "unit": "Effective Speedup (x)",
        },
    }


def lab_distributed_parallelism() -> dict:
    """Pipeline bubble fraction (p-1)/(m+p-1) across microbatch counts m for p=8 stages."""
    p = 8
    rows = []
    for m in [4, 8, 16, 32, 64]:
        bubble_pct = 100.0 * (p - 1) / (m + p - 1)
        rows.append({
            "stages_p": p,
            "microbatches_m": m,
            "pipeline_bubble_pct": round(bubble_pct, 2),
            "active_compute_pct": round(100.0 - bubble_pct, 2),
        })
    return {
        "title": "Pipeline Parallelism Bubble Fraction (p=8 stages vs microbatches m)",
        "rows": rows,
        "chart": {
            "labels": [f"m={r['microbatches_m']}" for r in rows],
            "values": [r["pipeline_bubble_pct"] for r in rows],
            "unit": "% GPU time lost to pipeline bubble",
        },
    }


def main() -> int:
    results = {
        "course": "MIT 6.5940 (Fall 2026) Zero-GPU Verification Lab",
        "labs": {
            "roofline_crossover": lab_roofline_crossover(),
            "quantization_outliers": lab_quantization_outliers(),
            "kv_cache_paging": lab_kv_cache_paging(),
            "nm_sparsity": lab_nm_sparsity(),
            "distributed_parallelism": lab_distributed_parallelism(),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} with {len(results['labs'])} deterministic zero-GPU verification labs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
