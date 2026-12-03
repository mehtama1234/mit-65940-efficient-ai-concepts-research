"""Cross-Repo Frontier Signal Atlas Bridge.

Reads real SHA-256 pinned `efficient_ai_systems_and_hardware_codesign` trends
from the sibling `frontier-signal-atlas` repository (with a graceful standalone
fallback if deployed inside a single-repo container) and maps each trend to an
executable RooflineOS Mission Compiler preset.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import REPO_ROOT

_PRESET_MAP: dict[str, str] = {
    "speculative-decoding-and-disaggregated-serving": "enterprise_coding_agent_70b",
    "paged-kv-and-sparse-long-context-serving": "enterprise_coding_agent_70b",
    "kernel-compilers-and-io-aware-execution": "enterprise_coding_agent_70b",
    "outlier-aware-low-bit-quantization": "enterprise_coding_agent_70b",
    "structured-nm-sparsity-and-hardware-pruning": "enterprise_coding_agent_70b",
    "efficient-multimodal-video-and-diffusion": "local_4k_video_studio",
    "hardware-codesigned-tinyml-and-edge-search": "robotics_drone_mcu_256kb",
    "distributed-parallelism-and-low-precision-training": "clinical_qlora_32b_single_gpu",
    "sparse-moe-routing-and-expert-parallelism": "clinical_qlora_32b_single_gpu",
}

_FALLBACK_SIGNALS: list[dict[str, Any]] = [
    {
        "slug": "speculative-decoding-and-disaggregated-serving",
        "title": "Speculative Decoding, Prefill/Decode Disaggregation & Serving Control",
        "maturity": "production_active",
        "fundamental_limit": "waiting_or_movement",
        "source_repo": "mit-65940-efficient-ai-concepts-research",
        "source_path": "analysis/why-ladder/production-serving-disaggregation-and-speculative-decoding.json",
        "source_sha256": "standalone_fallback",
        "gap_diagnosis": "Static speculation and co-located prefill/decode waste compute under diurnal load bursts.",
        "disproof_test": "Measure goodput/$ at B>=24 with speculation ON vs hysteresis OFF.",
        "recommended_preset_id": "enterprise_coding_agent_70b",
    },
    {
        "slug": "efficient-multimodal-video-and-diffusion",
        "title": "Efficient Multimodal, Video & Diffusion Generation (DC-AE, SANA, VAR, SVDQuant)",
        "maturity": "frontier_lab",
        "fundamental_limit": "waiting_or_movement",
        "source_repo": "mit-65940-efficient-ai-concepts-research",
        "source_path": "mml/efficient-vits-and-visual-autoregression.json",
        "source_sha256": "standalone_fallback",
        "gap_diagnosis": "8x VAEs and quadratic softmax attention price 4K visual generation out of consumer GPUs.",
        "disproof_test": "Measure attention MACs and VRAM on 2048px images for 8x+Softmax vs 32x+SANA+W4A4.",
        "recommended_preset_id": "local_4k_video_studio",
    },
    {
        "slug": "hardware-codesigned-tinyml-and-edge-search",
        "title": "Hardware-Co-Designed Edge Search, Patch SRAM & Ahead-of-Time MCU Codegen",
        "maturity": "production_active",
        "fundamental_limit": "boundary_constraint",
        "source_repo": "mit-65940-efficient-ai-concepts-research",
        "source_path": "mml/hardware-aware-nas-and-tinyml-sram.json",
        "source_sha256": "standalone_fallback",
        "gap_diagnosis": "Early activation maps overflow 256 KB MCU SRAM even when weights fit in 1 MB Flash.",
        "disproof_test": "Compare peak SRAM for full-frame vs 4x4 patch-based inference.",
        "recommended_preset_id": "robotics_drone_mcu_256kb",
    },
    {
        "slug": "distributed-parallelism-and-low-precision-training",
        "title": "3D/4D Distributed Parallelism & Native FP8/FP4 Pretraining / QLoRA",
        "maturity": "production_active",
        "fundamental_limit": "waiting_or_movement",
        "source_repo": "mit-65940-efficient-ai-concepts-research",
        "source_path": "mml/distributed-training-and-zero-fsdp.json",
        "source_sha256": "standalone_fallback",
        "gap_diagnosis": "Unsharded optimizer states and naive pipeline schedules stall multi-GPU clusters.",
        "disproof_test": "Measure per-GPU memory and bubble fraction across ZeRO-3 and microbatch scaling.",
        "recommended_preset_id": "clinical_qlora_32b_single_gpu",
    },
]


def load_frontier_signals() -> dict[str, Any]:
    """Load pinned efficient-AI trends from sibling frontier-signal-atlas repo if present."""
    atlas_trends = REPO_ROOT.parent / "frontier-signal-atlas" / "analysis" / "trends"
    signals: list[dict[str, Any]] = []
    source_mode = "frontier_signal_atlas_live"

    if atlas_trends.is_dir():
        for p in sorted(atlas_trends.glob("*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            if d.get("theme_id") != "efficient_ai_systems_and_hardware_codesign":
                continue
            slug = str(d.get("slug") or p.stem)
            wl = d.get("why_ladder") or {}
            lenses = d.get("three_lenses") or {}
            signals.append({
                "slug": slug,
                "title": d.get("title", slug),
                "maturity": d.get("maturity", "active"),
                "fundamental_limit": wl.get("fundamental_limit", "waiting_or_movement"),
                "source_repo": d.get("source_repo", "frontier-signal-atlas"),
                "source_path": d.get("source_path", str(p.name)),
                "source_sha256": d.get("source_sha256", ""),
                "gap_diagnosis": lenses.get("gap_diagnosis", ""),
                "disproof_test": wl.get("disproof_test", ""),
                "recommended_preset_id": _PRESET_MAP.get(slug, "enterprise_coding_agent_70b"),
            })

    if not signals:
        source_mode = "standalone_fallback"
        signals = list(_FALLBACK_SIGNALS)

    return {
        "telemetry_mode": source_mode,
        "claims_allowed": False,
        "theme_id": "efficient_ai_systems_and_hardware_codesign",
        "count": len(signals),
        "signals": signals,
    }
