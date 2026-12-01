#!/usr/bin/env python3
"""Lab 03: Linear Quantization Granularity (Per-Tensor vs Per-Group INT4) under Outliers (Zero-GPU)."""
from __future__ import annotations

import random


def _qdq_sym(vals: list[float], bits: int) -> list[float]:
    qmax = (1 << (bits - 1)) - 1
    amax = max((abs(v) for v in vals), default=1e-12)
    scale = amax / qmax if amax > 0 else 1.0
    return [max(-qmax, min(qmax, round(v / scale))) * scale for v in vals]


def _mse(a: list[float], b: list[float]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) / max(len(a), 1)


def simulate() -> dict:
    rng = random.Random(65940)
    vals = [rng.gauss(0.0, 0.5) for _ in range(256)]
    for idx in [11, 89, 173, 240]:
        vals[idx] = rng.choice([-1.0, 1.0]) * 25.0

    q_tensor = _qdq_sym(vals, 4)
    q_group32 = []
    for i in range(0, 256, 32):
        q_group32.extend(_qdq_sym(vals[i : i + 32], 4))
    q_group16 = []
    for i in range(0, 256, 16):
        q_group16.extend(_qdq_sym(vals[i : i + 16], 4))

    mse_t = _mse(vals, q_tensor)
    mse_g32 = _mse(vals, q_group32)
    mse_g16 = _mse(vals, q_group16)
    return {
        "lab_id": "lab03_quantization_granularity_and_qat",
        "topic": "Linear Quantization Granularity, Dynamic Range Calibration & QAT",
        "fundamental_limit": "information",
        "metrics": {
            "per_tensor_int4_mse": round(mse_t, 5),
            "per_group_32_int4_mse": round(mse_g32, 5),
            "per_group_16_int4_mse": round(mse_g16, 5),
            "group16_error_reduction_x": round(mse_t / max(mse_g16, 1e-12), 2),
        },
        "takeaway": f"Finer per-group (G=16) INT4 scaling isolates 50x outliers and cuts quantization MSE {round(mse_t / max(mse_g16, 1e-12), 2)}x compared to per-tensor INT4.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
