"""MCUNetV2 patch-based SRAM waterfall, OFA supernet amortization, and TinyEngine AOT solver (Lab 04)."""
from __future__ import annotations


def solve_edge_deployment(
    flash_budget_kb: float = 1024.0,
    sram_budget_kb: float = 256.0,
    latency_budget_ms: float = 50.0,
    input_resolution: int = 224,
    num_target_devices: int = 20,
    enable_patch_inference: bool = True,
    enable_tinyengine_inplace: bool = True,
) -> dict:
    scale = (input_resolution / 224.0) ** 2
    # 5 canonical MobileNetV2 / MCUNet stages (INT8 activations)
    raw_stages = [
        ("Stage 1 · Stem Conv (112×112)", 112 * 112 * 32 / 1024.0 * scale, 112 * 112 * 16 / 1024.0 * scale, True),
        ("Stage 2 · MBConv-1 (112×112×96)", 112 * 112 * 32 / 1024.0 * scale, 112 * 112 * 96 / 1024.0 * scale, True),
        ("Stage 3 · MBConv-2 (56×56×144)", 56 * 56 * 24 / 1024.0 * scale, 56 * 56 * 144 / 1024.0 * scale, True),
        ("Stage 4 · MBConv-3 (28×28×240)", 28 * 28 * 40 / 1024.0 * scale, 28 * 28 * 240 / 1024.0 * scale, False),
        ("Stage 5 · MBConv-4 (14×14×480)", 14 * 14 * 80 / 1024.0 * scale, 14 * 14 * 480 / 1024.0 * scale, False),
    ]
    patch_factor = (32.0 / 112.0) ** 2 if enable_patch_inference else 1.0  # 4x4 patch with 2px overlap
    inplace_mult = 0.65 if enable_tinyengine_inplace else 1.0
    waterfall = []
    for name, in_kb, out_kb, early in raw_stages:
        full_kb = in_kb + out_kb
        opt_kb = full_kb * (patch_factor if early else 1.0) * (inplace_mult if not early else 1.0)
        waterfall.append({
            "stage": name,
            "full_frame_kb": round(full_kb, 1),
            "optimized_kb": round(opt_kb, 1),
            "exceeds_sram": opt_kb > sram_budget_kb,
        })

    full_peak_kb = max(s["full_frame_kb"] for s in waterfall)
    opt_peak_kb = max(s["optimized_kb"] for s in waterfall)
    fits_sram = opt_peak_kb <= sram_budget_kb
    weights_flash_kb = round(min(flash_budget_kb * 0.72, 310.0), 1)
    est_latency_ms = round(38.0 * scale * (0.62 if enable_tinyengine_inplace else 1.0) * (1.06 if enable_patch_inference else 1.0), 1)
    ofa_savings_x = round(max(1.0, num_target_devices / 1.2), 2)

    return {
        "flash_budget_kb": flash_budget_kb,
        "sram_budget_kb": sram_budget_kb,
        "latency_budget_ms": latency_budget_ms,
        "weights_flash_kb": weights_flash_kb,
        "full_frame_peak_sram_kb": round(full_peak_kb, 1),
        "optimized_peak_sram_kb": round(opt_peak_kb, 1),
        "peak_sram_reduction_x": round(full_peak_kb / max(opt_peak_kb, 1e-6), 2),
        "fits_sram": fits_sram,
        "fits_latency": est_latency_ms <= latency_budget_ms,
        "estimated_latency_ms": est_latency_ms,
        "patch_grid": "4x4 (MCUNetV2)" if enable_patch_inference else "1x1 (Full Frame)",
        "tinyengine_codegen": "AOT In-Place Depthwise" if enable_tinyengine_inplace else "Generic Interpreter",
        "ofa_training_savings_x": ofa_savings_x,
        "waterfall": waterfall,
    }
