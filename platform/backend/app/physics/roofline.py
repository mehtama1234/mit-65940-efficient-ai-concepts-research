"""Roofline arithmetic intensity and FlashAttention IO-aware HBM traffic solvers (Lab 01)."""
from __future__ import annotations

from app.config import get_hardware


def compute_roofline(
    hardware_id: str = "h100_sxm_80gb",
    batch_tokens: int = 1,
    hidden_dim: int = 4096,
    bytes_per_elem: int = 2,
) -> dict:
    hw = get_hardware(hardware_id)
    peak = hw["peak_fp16_tflops"]
    bw = hw["hbm_bw_tb_s"]
    ridge = (peak * 1e12) / (bw * 1e12)
    flops = 2.0 * batch_tokens * hidden_dim * hidden_dim
    mem_bytes = bytes_per_elem * (batch_tokens * hidden_dim + hidden_dim * hidden_dim + batch_tokens * hidden_dim)
    ai = flops / mem_bytes
    achieved = min(peak, ai * bw)
    util_pct = 100.0 * achieved / peak
    return {
        "hardware_id": hw["id"],
        "hardware_name": hw["name"],
        "peak_tflops": peak,
        "hbm_bw_tb_s": bw,
        "ridge_point_flops_per_byte": round(ridge, 2),
        "batch_tokens": batch_tokens,
        "arithmetic_intensity": round(ai, 2),
        "achieved_tflops": round(achieved, 2),
        "utilization_pct": round(util_pct, 2),
        "regime": "memory_bound" if ai < ridge else "compute_bound",
    }


def flash_attention_traffic(seq_len: int = 4096, head_dim: int = 128, bytes_per_elem: int = 2) -> dict:
    naive_mb = (bytes_per_elem * (3 * seq_len * head_dim + 2 * seq_len * seq_len + seq_len * head_dim)) / (1024 * 1024)
    flash_mb = (bytes_per_elem * (4 * seq_len * head_dim)) / (1024 * 1024)
    return {
        "seq_len": seq_len,
        "head_dim": head_dim,
        "naive_hbm_mb": round(naive_mb, 2),
        "flash_hbm_mb": round(flash_mb, 2),
        "reduction_x": round(naive_mb / max(flash_mb, 1e-9), 2),
    }
