"""Cross-Repo Frontier Signal Atlas Bridge.

Reads real SHA-256 pinned `efficient_ai_systems_and_hardware_codesign` trends
from the sibling `frontier-signal-atlas` repository (with a graceful standalone
fallback if deployed inside a single-repo container) and maps each trend to an
executable RooflineOS Mission Compiler preset.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from app.config import HARDWARE_CATALOG, REPO_ROOT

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
    "test-time-search-coverage": "enterprise_coding_agent_70b",
    "verifier-proxy-hacking": "enterprise_coding_agent_70b",
    "rlvr-verifiable-reasoning": "enterprise_coding_agent_70b",
    "inference-aware-and-test-time-scaling-laws": "clinical_qlora_32b_single_gpu",
    "mpc-learned-dynamics-safety": "robotics_drone_mcu_256kb",
    "sim-to-real-covariate-shift": "robotics_drone_mcu_256kb",
    "spatial-4d-and-world-action-models": "robotics_drone_mcu_256kb",
    "autoregressive-video-rollout-forcing": "local_4k_video_studio",
    "latent-jepa-vs-pixel-world-models": "local_4k_video_studio",
    "diffusion-visuomotor-policies": "robotics_drone_mcu_256kb",
}

_THEME_IDS = (
    "efficient_ai_systems_and_hardware_codesign",
    "test_time_compute_and_self_improvement",
    "physical_ai_control_and_world_models",
)
_FUNDAMENTAL_LIMITS = {"information", "waiting_or_movement", "feedback_or_delay", "sample_support",
                       "boundary_constraint", "incentive_or_proxy_gap"}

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
    """Load validated trends for efficient AI, test-time compute, and physical AI/control."""
    configured_root = os.environ.get("FRONTIER_SIGNAL_ATLAS_ROOT")
    atlas_root = Path(configured_root).resolve() if configured_root else REPO_ROOT.parent / "frontier-signal-atlas"
    atlas_trends = atlas_root / "analysis" / "trends"
    signals: list[dict[str, Any]] = []
    source_mode = "frontier_signal_atlas_live"
    theme_meta: dict[str, dict[str, Any]] = {}

    try:
        taxonomy = json.loads((atlas_root / "data" / "taxonomy.json").read_text(encoding="utf-8"))
        theme_meta = {item["id"]: item for item in taxonomy.get("themes", []) if item.get("id") in _THEME_IDS}
    except (OSError, ValueError, TypeError):
        theme_meta = {}

    if atlas_trends.is_dir():
        for p in sorted(atlas_trends.glob("*.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            theme_id = d.get("theme_id")
            if theme_id not in _THEME_IDS:
                continue
            slug = str(d.get("slug") or p.stem)
            wl = d.get("why_ladder") or {}
            lenses = d.get("three_lenses") or {}
            source_sha256 = str(d.get("source_sha256") or "")
            source_repo = str(d.get("source_repo") or "")
            source_path = str(d.get("source_path") or "")
            fundamental_limit = wl.get("fundamental_limit")
            disproof_test = str(wl.get("disproof_test") or "").strip()
            if (not re.fullmatch(r"[0-9a-f]{64}", source_sha256) or not source_repo or not source_path or
                    fundamental_limit not in _FUNDAMENTAL_LIMITS or not disproof_test):
                continue
            signals.append({
                "slug": slug,
                "theme_id": theme_id,
                "title": d.get("title", slug),
                "maturity": d.get("maturity", "active"),
                "fundamental_limit": fundamental_limit,
                "source_repo": source_repo,
                "source_path": source_path,
                "source_sha256": source_sha256,
                "review_status": d.get("review_status", "draft_awaiting_meaning_review"),
                "claims_allowed": False,
                "inspection_scope": d.get("inspection_scope", ""),
                "academia_signal": lenses.get("academia_signal", ""),
                "industrial_lab_signal": lenses.get("industrial_lab_signal", ""),
                "industry_signal": lenses.get("industry_signal", ""),
                "gap_diagnosis": lenses.get("gap_diagnosis", ""),
                "disproof_test": disproof_test,
                "recommended_preset_id": _PRESET_MAP.get(slug),
            })

    if not signals:
        source_mode = "standalone_fallback"
        signals = list(_FALLBACK_SIGNALS)
        for signal in signals:
            signal.setdefault("theme_id", "efficient_ai_systems_and_hardware_codesign")
            signal.setdefault("review_status", "draft_awaiting_meaning_review")
            signal.setdefault("claims_allowed", False)
            signal.setdefault("inspection_scope", "standalone_fallback")

    counts = {theme_id: sum(1 for signal in signals if signal["theme_id"] == theme_id) for theme_id in _THEME_IDS}
    themes = [{"theme_id": theme_id,
               "title": theme_meta.get(theme_id, {}).get("title", theme_id),
               "primary_limits": theme_meta.get(theme_id, {}).get("primary_limits", []),
               "count": counts[theme_id]} for theme_id in _THEME_IDS if counts[theme_id] > 0]
    return {
        "telemetry_mode": source_mode,
        "claims_allowed": False,
        "theme_id": "efficient_ai_systems_and_hardware_codesign",
        "theme_ids": [theme["theme_id"] for theme in themes],
        "themes": themes,
        "count": len(signals),
        "unresolved_slugs": [signal["slug"] for signal in signals if not signal["recommended_preset_id"]],
        "signals": signals,
    }


def compile_cross_domain_missions(signal_slugs: list[str]) -> dict[str, Any]:
    """Compile candidates from operator-selected, source-pinned signals across distinct themes."""
    if len(signal_slugs) < 2 or len(signal_slugs) > 6 or len(set(signal_slugs)) != len(signal_slugs):
        raise ValueError("select 2..6 distinct signal slugs")
    atlas = load_frontier_signals()
    if atlas["telemetry_mode"] != "frontier_signal_atlas_live":
        raise ValueError("a live sibling Frontier Signal Atlas checkout is required for cross-domain synthesis")
    by_slug = {signal["slug"]: signal for signal in atlas["signals"]}
    unknown = sorted(set(signal_slugs) - set(by_slug))
    if unknown:
        raise ValueError(f"unknown or unpinned signal slugs: {', '.join(unknown)}")
    selected = [by_slug[slug] for slug in signal_slugs]
    if len({signal["theme_id"] for signal in selected}) < 2:
        raise ValueError("cross-domain missions require signals from at least two distinct themes")
    preset_ids = sorted({signal["recommended_preset_id"] for signal in selected if signal["recommended_preset_id"]})
    if not preset_ids:
        raise ValueError("selected signals do not have a supported mission-preset mapping")

    from app.services.mission_compiler import MISSION_PRESETS, compile_mission

    candidates = []
    for preset_id in preset_ids:
        payload = dict(MISSION_PRESETS[preset_id])
        payload.pop("preset_id", None)
        compiled = compile_mission(**payload)
        candidates.append({
            "preset_id": preset_id,
            "mission_name": compiled["mission_name"],
            "modality": compiled["modality"],
            "hardware_id": compiled["hardware_id"],
            "hardware_name": compiled["hardware_name"],
            "device_count": payload["num_devices"],
            "hbm_gb_per_device": HARDWARE_CATALOG[compiled["hardware_id"]]["hbm_gb"],
            "hourly_cost_per_device_usd": compiled["hourly_usd_per_device"],
            "hourly_fleet_cost_usd": round(compiled["hourly_usd_per_device"] * payload["num_devices"], 3),
            "free_kv_or_activation_gb": compiled["free_kv_or_act_gb"],
            "roofline_b1_util_pct": compiled["roofline_b1_util_pct"],
            "hysteresis": compiled["hysteresis"],
            "verdict": compiled["verdict"],
            "kill_criterion": compiled["kill_criterion"],
        })
    sources = [{key: signal[key] for key in
                ("slug", "theme_id", "title", "fundamental_limit", "source_repo", "source_path",
                 "source_sha256", "review_status", "claims_allowed", "disproof_test", "recommended_preset_id")}
               for signal in selected]
    return {"telemetry_mode": "simulated_physics_kernel", "research_source_mode": atlas["telemetry_mode"],
            "claims_allowed": False, "synthesis_method": "operator_selected_signals_grouped_by_declared_preset_mapping",
            "source_signals": sources, "candidates": candidates,
            "unresolved_slugs": [signal["slug"] for signal in selected if not signal["recommended_preset_id"]]}
