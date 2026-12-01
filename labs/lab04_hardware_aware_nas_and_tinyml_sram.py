#!/usr/bin/env python3
"""Lab 04: MCUNetV2 Patch-Based Peak SRAM Budgeting & OFA Supernet Amortization (Zero-GPU)."""
from __future__ import annotations


def simulate() -> dict:
    sram_budget_kb = 256.0
    # Early MobileNetV2 inverted residual stage: 112x112x32 input + 112x112x96 expanded (INT8 = 1 byte)
    full_frame_peak_kb = ((112 * 112 * 32) + (112 * 112 * 96)) / 1024.0
    # MCUNetV2 4x4 patch slicing (with 2-pixel border overlap -> 32x32 patch)
    patch_peak_kb = ((32 * 32 * 32) + (32 * 32 * 96)) / 1024.0
    # OFA amortization across 20 hardware targets (1.2x supernet cost vs 20x independent NAS runs)
    ofa_training_reduction_x = round(20.0 / 1.2, 2)
    return {
        "lab_id": "lab04_hardware_aware_nas_and_tinyml_sram",
        "topic": "Hardware-Aware NAS (OFA/NAAS), Knowledge Distillation & MCUNet TinyML",
        "fundamental_limit": "boundary_constraint",
        "metrics": {
            "mcu_sram_budget_kb": sram_budget_kb,
            "full_frame_peak_activation_kb": round(full_frame_peak_kb, 1),
            "patch_4x4_peak_activation_kb": round(patch_peak_kb, 1),
            "peak_sram_reduction_x": round(full_frame_peak_kb / patch_peak_kb, 2),
            "fits_256kb_sram_with_patches": patch_peak_kb <= sram_budget_kb,
            "ofa_20_device_training_savings_x": ofa_training_reduction_x,
        },
        "takeaway": f"Full-frame early activations ({round(full_frame_peak_kb,1)} KB) overflow 256 KB SRAM, while 4x4 patch inference shrinks peak activation SRAM {round(full_frame_peak_kb / patch_peak_kb, 1)}x to {round(patch_peak_kb,1)} KB.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
