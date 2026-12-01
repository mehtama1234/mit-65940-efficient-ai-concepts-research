#!/usr/bin/env python3
"""Lab 05: SmoothQuant Outlier Migration & PagedAttention KV-Cache Fragmentation (Zero-GPU)."""
from __future__ import annotations

import math
import random


def _qdq(vals: list[float], bits: int) -> list[float]:
    qmax = (1 << (bits - 1)) - 1
    amax = max((abs(v) for v in vals), default=1e-12)
    scale = amax / qmax if amax > 0 else 1.0
    return [max(-qmax, min(qmax, round(v / scale))) * scale for v in vals]


def simulate() -> dict:
    rng = random.Random(65940)
    # Part A: SmoothQuant migration under 50x activation outliers
    x = [rng.gauss(0.0, 0.5) for _ in range(256)]
    w = [rng.gauss(0.0, 0.5) for _ in range(256)]
    for idx in [7, 63, 141, 219]:
        x[idx] = rng.choice([-1.0, 1.0]) * 25.0
    exact = [a * b for a, b in zip(x, w)]
    xq_raw, wq_raw = _qdq(x, 4), _qdq(w, 4)
    mse_raw = sum((e - a * b) ** 2 for e, a, b in zip(exact, xq_raw, wq_raw)) / 256.0
    s = [math.sqrt(max(abs(a), 0.25) / max(abs(b), 0.25)) for a, b in zip(x, w)]
    xq_sm, wq_sm = _qdq([a / sc for a, sc in zip(x, s)], 4), _qdq([b * sc for b, sc in zip(w, s)], 4)
    mse_sm = sum((e - a * b) ** 2 for e, a, b in zip(exact, xq_sm, wq_sm)) / 256.0

    # Part B: PagedAttention fragmentation across 64 requests
    max_seq, block_sz = 2048, 16
    lengths = [rng.randint(64, 1400) for _ in range(64)]
    used = sum(lengths)
    contig = len(lengths) * max_seq
    paged = sum(((l + block_sz - 1) // block_sz) * block_sz for l in lengths)
    contig_waste = round(100.0 * (contig - used) / contig, 2)
    paged_waste = round(100.0 * (paged - used) / paged, 2)
    return {
        "lab_id": "lab05_llm_outlier_quantization_and_kv_paging",
        "topic": "LLM Activation Outliers (SmoothQuant/AWQ) & Paged KV-Cache Serving",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "naive_int4_outlier_mse": round(mse_raw, 5),
            "smoothquant_int4_mse": round(mse_sm, 5),
            "smoothquant_error_reduction_x": round(mse_raw / max(mse_sm, 1e-12), 2),
            "contiguous_kv_waste_pct": contig_waste,
            "paged_kv_waste_pct": paged_waste,
            "paged_batch_capacity_gain_x": round(contig / paged, 2),
        },
        "takeaway": f"SmoothQuant cuts outlier INT4 error {round(mse_raw / max(mse_sm, 1e-12), 1)}x, while PagedAttention drops KV waste from {contig_waste}% to {paged_waste}% ({round(contig / paged, 2)}x batch capacity).",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
