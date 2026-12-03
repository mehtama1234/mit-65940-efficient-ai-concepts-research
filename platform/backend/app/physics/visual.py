"""FastGen Visual & Video Generation physics solver (MIT 6.5940 Lec 16-19: DC-AE, SANA, Radial Attention, VAR/HART, SVDQuant)."""
from __future__ import annotations

import math
from typing import Any


def plan_visual_generation(
    resolution: int = 1024,
    dcae_factor: int = 32,
    attention_mode: str = "sana_linear",
    video_frames: int = 1,
    model_params_b: float = 1.6,
    enable_svdquant_w4a4: bool = True,
    generation_paradigm: str = "diffusion_dit",
    denoise_steps: int = 20,
    target_vram_gb: float = 16.0,
) -> dict[str, Any]:
    """Compute latent token reduction, attention MACs, step count, and SVDQuant W4A4 VRAM footprint."""
    # Spatial compression: DC-AE 8x vs 32x vs 64x
    factor = dcae_factor if dcae_factor in (8, 32, 64) else 32
    frames = max(1, video_frames)
    if attention_mode == "radial_video" and frames < 16:
        frames = 16

    baseline_tokens_per_frame = max(1, (resolution // 8) ** 2)
    tokens_per_frame = max(1, (resolution // factor) ** 2)
    token_reduction_x = round(baseline_tokens_per_frame / tokens_per_frame, 2)
    quadratic_attn_reduction_x = round(token_reduction_x ** 2, 2)

    total_tokens = tokens_per_frame * frames
    baseline_total_tokens = baseline_tokens_per_frame * frames

    # DiT backbone dimensions (SANA-1.6B / FLUX-class scaled head geometry)
    hidden_dim = 1536 if model_params_b <= 3.0 else 3072
    head_dim = 64
    num_layers = 20 if model_params_b <= 3.0 else 32

    # Attention MACs per denoising step across all layers (GFLOPs = 2 * MACs / 1e9)
    softmax_gflops_baseline = (2.0 * (baseline_total_tokens ** 2) * hidden_dim * num_layers) / 1e9
    softmax_gflops_dcae = (2.0 * (total_tokens ** 2) * hidden_dim * num_layers) / 1e9
    sana_linear_gflops = (2.0 * total_tokens * hidden_dim * head_dim * num_layers) / 1e9

    # Radial Attention spatiotemporal decay sparsity O(N log N) for long video
    radial_active_ratio = min(1.0, (math.log2(max(total_tokens, 2)) * 8.0) / max(total_tokens, 1))
    radial_video_gflops = softmax_gflops_dcae * radial_active_ratio

    if attention_mode == "sana_linear":
        selected_attn_gflops = sana_linear_gflops
        attn_label = "SANA ReLU Linear Attention O(N·d)"
    elif attention_mode == "radial_video":
        selected_attn_gflops = radial_video_gflops
        attn_label = f"Radial Attention O(N log N) ({round((1.0 - radial_active_ratio) * 100, 1)}% sparse)"
    else:
        attention_mode = "softmax"
        selected_attn_gflops = softmax_gflops_dcae
        attn_label = "Standard Softmax Attention O(N²)"

    attn_compute_reduction_x = round(softmax_gflops_baseline / max(selected_attn_gflops, 1e-6), 2)

    # Generation steps: Diffusion DiT vs VAR/HART next-scale autoregressive pyramid
    if generation_paradigm == "var_hart":
        effective_steps = 10
        paradigm_label = "VAR / HART Coarse-to-Fine Next-Scale (10 scales)"
    else:
        generation_paradigm = "diffusion_dit"
        effective_steps = denoise_steps
        paradigm_label = f"Diffusion DiT ({effective_steps} steps)"

    # VRAM footprint: FP16 baseline vs SVDQuant W4A4 + Rank-16 FP16 branch
    fp16_weights_gb = model_params_b * 2.0
    fp16_act_gb = (baseline_total_tokens * hidden_dim * 2 * 4) / (1024 ** 3) + 1.2
    fp16_total_vram_gb = round(fp16_weights_gb + fp16_act_gb, 2)

    opt_weights_gb = model_params_b * (0.56 if enable_svdquant_w4a4 else 2.0)
    opt_act_gb = (total_tokens * hidden_dim * (0.75 if enable_svdquant_w4a4 else 2.0) * 4) / (1024 ** 3) + 0.65
    optimized_vram_gb = round(opt_weights_gb + opt_act_gb, 2)
    vram_reduction_x = round(fp16_total_vram_gb / max(optimized_vram_gb, 0.1), 2)
    fits_target_vram = optimized_vram_gb <= target_vram_gb

    # Estimated end-to-end latency on reference 165 TFLOP/s FP16 (or 330 TOPS W4A4) consumer/edge GPU
    # Include FFN compute per step: 12 * N * D^2 * L / 1e9 GFLOPs
    ffn_gflops_baseline = (12.0 * baseline_total_tokens * (hidden_dim ** 2) * num_layers) / 1e9
    ffn_gflops_opt = (12.0 * total_tokens * (hidden_dim ** 2) * num_layers) / 1e9

    baseline_step_gflops = softmax_gflops_baseline + ffn_gflops_baseline
    opt_step_gflops = selected_attn_gflops + ffn_gflops_opt

    effective_tflops = 310.0 if enable_svdquant_w4a4 else 165.0
    baseline_latency_ms = round((baseline_step_gflops * max(denoise_steps, 20) / 165.0), 1)
    optimized_latency_ms = round((opt_step_gflops * effective_steps / effective_tflops), 1)
    total_speedup_x = round(baseline_latency_ms / max(optimized_latency_ms, 0.1), 2)

    comparisons = [
        {
            "metric": "Latent Tokens / Frame",
            "baseline_label": "8x VAE",
            "baseline_val": baseline_tokens_per_frame,
            "optimized_label": f"DC-AE {factor}x",
            "optimized_val": tokens_per_frame,
            "unit": "tokens",
            "reduction_x": token_reduction_x,
        },
        {
            "metric": "Attention GFLOPs / Step",
            "baseline_label": "8x + Softmax",
            "baseline_val": round(softmax_gflops_baseline, 2),
            "optimized_label": f"{factor}x + {attention_mode}",
            "optimized_val": round(selected_attn_gflops, 2),
            "unit": "GFLOPs",
            "reduction_x": attn_compute_reduction_x,
        },
        {
            "metric": "VRAM Footprint",
            "baseline_label": "FP16 Baseline",
            "baseline_val": fp16_total_vram_gb,
            "optimized_label": "SVDQuant W4A4" if enable_svdquant_w4a4 else "FP16",
            "optimized_val": optimized_vram_gb,
            "unit": "GB",
            "reduction_x": vram_reduction_x,
        },
    ]

    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "resolution": resolution,
        "dcae_factor": factor,
        "attention_mode": attention_mode,
        "attention_label": attn_label,
        "video_frames": frames,
        "generation_paradigm": generation_paradigm,
        "paradigm_label": paradigm_label,
        "effective_steps": effective_steps,
        "enable_svdquant_w4a4": enable_svdquant_w4a4,
        "baseline_tokens_per_frame": baseline_tokens_per_frame,
        "tokens_per_frame": tokens_per_frame,
        "total_tokens": total_tokens,
        "token_reduction_x": token_reduction_x,
        "quadratic_attn_reduction_x": quadratic_attn_reduction_x,
        "softmax_gflops_baseline": round(softmax_gflops_baseline, 3),
        "softmax_gflops_dcae": round(softmax_gflops_dcae, 3),
        "sana_linear_gflops": round(sana_linear_gflops, 3),
        "radial_video_gflops": round(radial_video_gflops, 3),
        "radial_sparsity_pct": round((1.0 - radial_active_ratio) * 100.0, 1),
        "selected_attn_gflops": round(selected_attn_gflops, 3),
        "attn_compute_reduction_x": attn_compute_reduction_x,
        "fp16_vram_gb": fp16_total_vram_gb,
        "optimized_vram_gb": optimized_vram_gb,
        "vram_reduction_x": vram_reduction_x,
        "target_vram_gb": target_vram_gb,
        "fits_target_vram": fits_target_vram,
        "baseline_latency_ms": baseline_latency_ms,
        "optimized_latency_ms": optimized_latency_ms,
        "total_speedup_x": total_speedup_x,
        "comparisons": comparisons,
    }
