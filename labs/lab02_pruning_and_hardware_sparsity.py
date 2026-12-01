#!/usr/bin/env python3
"""Lab 02: Unstructured CSR vs Structured 2:4 N:M Sparsity Hardware Speedup (Zero-GPU)."""
from __future__ import annotations


def simulate() -> dict:
    # Deterministic storage & effective execution cost model for 4096x4096 FP16 matrix at 50% sparsity
    elems = 4096 * 4096
    dense_bytes = elems * 2
    # 50% Unstructured CSR: 0.5*elems FP16 values + 0.5*elems 32-bit col indices + row ptrs
    csr_bytes = int(0.5 * elems * (2 + 4) + 4097 * 4)
    # 2:4 Structured: 0.5*elems FP16 values + 2 bits metadata per non-zero (0.25 bytes)
    nm24_bytes = int(0.5 * elems * (2 + 0.25))
    # Relative latency (dense = 1.0): CSR suffers irregular fetch/warp divergence (1.10x), 2:4 hits Sparse Tensor Core (0.58x)
    csr_speedup = round(1.0 / 1.10, 2)
    nm24_speedup = round(1.0 / 0.58, 2)
    return {
        "lab_id": "lab02_pruning_and_hardware_sparsity",
        "topic": "Neural Network Pruning, Ratio Search & Hardware Sparsity",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "dense_mb": round(dense_bytes / (1024 * 1024), 2),
            "unstructured_50pct_csr_mb": round(csr_bytes / (1024 * 1024), 2),
            "structured_2_4_mb": round(nm24_bytes / (1024 * 1024), 2),
            "unstructured_50pct_effective_speedup_x": csr_speedup,
            "structured_2_4_effective_speedup_x": nm24_speedup,
        },
        "takeaway": f"At 50% sparsity, unstructured CSR balloons pointer overhead ({round(csr_bytes/(1024*1024),1)} MB vs {round(dense_bytes/(1024*1024),1)} MB dense, {csr_speedup}x), whereas 2:4 structured sparsity shrinks footprint to {round(nm24_bytes/(1024*1024),1)} MB and achieves {nm24_speedup}x.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
