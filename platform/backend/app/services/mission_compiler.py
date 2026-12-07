"""Unified End-to-End Mission Compiler coupling BitSmith, ElasticServe/roofline-router, TinyForge, FastGen, and ClusterCoPilot."""
from __future__ import annotations

import json
from typing import Any

from app.config import get_hardware
from app.physics.cluster import plan_cluster
from app.physics.compression import evaluate_quant_recipes
from app.physics.edge import solve_edge_deployment
from app.physics.roofline import compute_roofline
from app.physics.visual import plan_visual_generation
from app.services.regime_controller import run_serving_simulation

MISSION_PRESETS: dict[str, dict[str, Any]] = {
    "enterprise_coding_agent_70b": {
        "preset_id": "enterprise_coding_agent_70b",
        "name": "Enterprise 70B Coding-Agent Fleet (8× H100)",
        "modality": "llm",
        "model_params_b": 70.0,
        "hardware_id": "h100_sxm_80gb",
        "num_devices": 8,
        "slo_ttft_ms": 500.0,
        "slo_tpot_ms": 35.0,
        "outlier_magnitude_x": 50.0,
        "target_bits": 4,
        "context_tokens": 131072,
    },
    "local_4k_video_studio": {
        "preset_id": "local_4k_video_studio",
        "name": "Local 4K Visual & Video Studio (1× RTX 5090)",
        "modality": "visual_diffusion",
        "model_params_b": 12.0,
        "hardware_id": "rtx_5090_32gb",
        "num_devices": 1,
        "slo_ttft_ms": 1200.0,
        "slo_tpot_ms": 60.0,
        "outlier_magnitude_x": 45.0,
        "target_bits": 4,
        "context_tokens": 4096,
    },
    "robotics_drone_mcu_256kb": {
        "preset_id": "robotics_drone_mcu_256kb",
        "name": "Autonomous Drone Vision MCU (256 KB SRAM / 20-Chip Fleet)",
        "modality": "edge_mcu",
        "model_params_b": 0.004,
        "hardware_id": "cortex_m7_256kb",
        "num_devices": 20,
        "slo_ttft_ms": 50.0,
        "slo_tpot_ms": 50.0,
        "outlier_magnitude_x": 10.0,
        "target_bits": 8,
        "context_tokens": 224,
    },
    "clinical_qlora_32b_single_gpu": {
        "preset_id": "clinical_qlora_32b_single_gpu",
        "name": "Multi-Tenant 32B Clinical Adaptation (Single 48 GB GPU)",
        "modality": "posttrain_peft",
        "model_params_b": 32.0,
        "hardware_id": "rtx_5090_32gb",
        "num_devices": 1,
        "slo_ttft_ms": 400.0,
        "slo_tpot_ms": 35.0,
        "outlier_magnitude_x": 50.0,
        "target_bits": 4,
        "context_tokens": 32768,
    },
}


def compile_mission(
    name: str = "Custom Efficient AI Mission",
    modality: str = "llm",
    model_params_b: float = 70.0,
    hardware_id: str = "h100_sxm_80gb",
    num_devices: int = 8,
    slo_ttft_ms: float = 500.0,
    slo_tpot_ms: float = 35.0,
    outlier_magnitude_x: float = 50.0,
    target_bits: int = 4,
    context_tokens: int = 131072,
) -> dict[str, Any]:
    hw = get_hardware(hardware_id)
    model_family = "llm_70b" if model_params_b >= 50 else ("llm_32b" if model_params_b >= 20 else "diffusion_8b")

    # Stage 1: Precision & Outlier Compilation (BitSmith)
    quant = evaluate_quant_recipes(
        model_family=model_family,
        modality=modality,
        outlier_magnitude_x=outlier_magnitude_x,
        target_bits=target_bits,
        alpha=0.5,
    )
    winner_quant = quant["winner"]
    quant_weight_gb = winner_quant["estimated_weight_memory_gb"]

    # Stage 2: Cross-layer Memory & Capacity Coupling
    total_hbm_gb = hw["hbm_gb"] * num_devices
    free_kv_or_act_gb = round(max(0.0, total_hbm_gb - quant_weight_gb * 1.15), 1)
    roof_b1 = compute_roofline(hardware_id=hardware_id, batch_tokens=1)

    stages: list[dict[str, Any]] = [
        {
            "stage": "1. Precision & Outlier Compiler (BitSmith)",
            "decision": winner_quant["method"],
            "metric": f"{winner_quant['synthetic_mse_reduction_x']}x synthetic MSE ratio · estimated weight memory {quant_weight_gb} GB · task quality not evaluated",
            "paper": "SmoothQuant / AWQ / SVDQuant / NVFP4",
        }
    ]

    router_yaml = ""
    launch_sh = ""
    verdict = "SIMULATED_FEASIBLE"
    kill_summary = ""

    if modality == "edge_mcu":
        edge = solve_edge_deployment(
            flash_budget_kb=1024.0,
            sram_budget_kb=256.0,
            latency_budget_ms=slo_ttft_ms,
            input_resolution=int(min(512, max(64, context_tokens))),
            num_target_devices=num_devices,
            enable_patch_inference=True,
            enable_tinyengine_inplace=True,
        )
        stages.extend([
            {
                "stage": "2. Peak-SRAM & Patch Scheduler (TinyForge)",
                "decision": f"{edge['patch_grid']} + {edge['tinyengine_codegen']}",
                "metric": f"{edge['full_frame_peak_sram_kb']} KB -> {edge['optimized_peak_sram_kb']} KB ({edge['peak_sram_reduction_x']}x cut) · Fits 256 KB: {edge['fits_sram']}",
                "paper": "MCUNetV2 & TinyEngine",
            },
            {
                "stage": "3. Fleet Architecture Amortization (OFA)",
                "decision": f"1 shared supernet sliced across {num_devices} chips",
                "metric": f"{edge['ofa_training_savings_x']}x training compute saved · Est latency {edge['estimated_latency_ms']} ms",
                "paper": "Once-for-All (ICLR 2020)",
            },
        ])
        verdict = "SIMULATED_FEASIBLE" if (edge["fits_sram"] and edge["fits_latency"]) else "SIMULATED_INFEASIBLE"
        kill_summary = f"Peak SRAM {edge['optimized_peak_sram_kb']} KB <= 256 KB and latency {edge['estimated_latency_ms']} ms <= {slo_ttft_ms} ms."
        router_yaml = f"# Edge AOT Target Config (No HTTP Proxy)\ntarget: {hw['id']}\npatch_grid: \"{edge['patch_grid']}\"\ncodegen: \"{edge['tinyengine_codegen']}\"\nsram_cap_kb: 256\n"
        launch_sh = f"#!/usr/bin/env bash\n# TinyForge AOT Codegen Build\necho 'Compiling MCUNetV2 {edge['patch_grid']} binary for {hw['id']} (peak {edge['optimized_peak_sram_kb']} KB SRAM)'\n"

    elif modality == "visual_diffusion":
        vis = plan_visual_generation(
            resolution=2048,
            dcae_factor=32,
            attention_mode="sana_linear",
            video_frames=16,
            model_params_b=model_params_b,
            enable_svdquant_w4a4=True,
            generation_paradigm="var_hart",
            target_vram_gb=hw["hbm_gb"],
        )
        est_lat_s = round(vis["optimized_latency_ms"] / 1000.0, 2)
        stages.extend([
            {
                "stage": "2. Latent Compression & Linear Attention (FastGen)",
                "decision": f"DC-AE 32x + {vis['attention_label']} + {vis['paradigm_label']}",
                "metric": f"{vis['quadratic_attn_reduction_x']}x fewer pairs · {vis['attn_compute_reduction_x']}x attn cut · {vis['optimized_vram_gb']} GB VRAM",
                "paper": "DC-AE, SANA, EfficientViT, VAR/HART, SVDQuant",
            },
            {
                "stage": "3. Consumer GPU Fit & Roofline Check",
                "decision": f"Fits {hw['name']} ({hw['hbm_gb']} GB)",
                "metric": f"Est latency {est_lat_s} s ({vis['total_speedup_x']}x vs FP16) · Headroom {round(max(0.0, hw['hbm_gb'] - vis['optimized_vram_gb']), 1)} GB",
                "paper": "MIT 6.5940 Lec 16-18",
            },
        ])
        verdict = "SIMULATED_FEASIBLE" if vis["fits_target_vram"] else "SIMULATED_INFEASIBLE"
        kill_summary = f"W4A4 VRAM {vis['optimized_vram_gb']} GB <= {hw['hbm_gb']} GB; verify fine-text fidelity vs FP16."
        router_yaml = f"service: fastgen-visual-runtime\nhardware: {hw['id']}\ndcae_factor: 32\nattention: sana_linear\ngenerator: var_hart\nquantization: svdquant_w4a4_r16\n"
        launch_sh = f"#!/usr/bin/env bash\n# FastGen Interactive Visual Runtime\necho 'Launching DC-AE 32x + SANA + SVDQuant W4A4 on {hw['id']} ({vis['optimized_vram_gb']} GB VRAM)'\n"

    else:
        # LLM Serving / Post-Training full 4-stage compilation
        serving = run_serving_simulation(
            hardware_id=hardware_id,
            num_gpus=num_devices,
            model_params_b=model_params_b,
            slo_ttft_ms=slo_ttft_ms,
            slo_tpot_ms=slo_tpot_ms,
            workload_profile="coding_agents_heavy" if modality == "llm" else "mixed_chat_and_coding_agents",
            enable_duo_attention=True,
            retrieval_head_ratio=0.25,
        )
        peft = plan_cluster(
            mode="posttrain" if modality == "posttrain_peft" else "pretrain",
            model_params_b=model_params_b,
            num_gpus=max(num_devices, 8) if modality == "llm" else 1,
            gpu_hbm_gb=48.0 if modality == "posttrain_peft" else hw["hbm_gb"],
            microbatches=48,
            precision="block_fp8",
        )
        b_off = int(hw["b_spec_off"])
        b_on = int(b_off * 0.75)
        stages.extend([
            {
                "stage": "2. Memory, KV Paging & Long Context (ElasticServe)",
                "decision": f"PagedAttention (B=16) + DuoAttention (25% retrieval) · {free_kv_or_act_gb} GB KV headroom",
                "metric": f"KV waste {serving['summary']['kv_waste_contiguous_pct']}% -> {serving['summary']['kv_waste_paged_pct']}% · 128k KV cut {serving['summary']['duo_kv_reduction_x']}x",
                "paper": "PagedAttention (SOSP 23) · StreamingLLM / DuoAttention / LServe",
            },
            {
                "stage": "3. Regime-Aware Proxy Policy (roofline-router)",
                "decision": f"Speculation ON <= {b_on}, OFF >= {b_off} (deadband [{b_on+1}..{b_off-1}]) + Prefix Affinity",
                "metric": f"+{serving['summary']['goodput_gain_vs_coloc_pct']}% goodput vs co-located · ${serving['summary']['cost_per_million_tokens_usd']}/1M tok",
                "paper": "DistServe (OSDI 24) · EAGLE-3 (NeurIPS 25)",
            },
            {
                "stage": "4. Training / Adaptation Plan (ClusterCoPilot)",
                "decision": peft.get("recommended_recipe") or f"3D ({peft['dp']}x{peft['tp']}x{peft['pp']}) + ZeRO-{peft['zero_stage']} + Block-FP8",
                "metric": (
                    f"QLoRA {peft['qlora_4bit_gb']} GB ({peft['qlora_reduction_x']}x cut vs Full FT {peft['full_finetune_gb']} GB)"
                    if peft["mode"] == "posttrain"
                    else f"Bubble {peft['pipeline_bubble_pct']}% · ZeRO-3 {peft['zero3_state_per_gpu_gb']} GB/GPU"
                ),
                "paper": "QLoRA (NeurIPS 23) · ZeRO/FSDP · Alpa & PowerSGD (Lec 19 & 22)",
            },
        ])
        verdict = "SIMULATED_FEASIBLE" if serving["summary"]["goodput_gain_vs_coloc_pct"] > 0 else "SIMULATED_REVIEW_REQUIRED"
        kill_summary = f"Goodput gain +{serving['summary']['goodput_gain_vs_coloc_pct']}% vs co-located; disable speculation >= {b_off} concurrency."
        router_yaml = (
            f"service: roofline-router\n"
            f"hardware: {hw['id']}\n"
            f"backends:\n"
            f"  - http://worker-prefill-0:8001\n"
            f"  - http://worker-decode-0:8002\n"
            f"hysteresis:\n"
            f"  speculation_on_lte: {b_on}\n"
            f"  speculation_off_gte: {b_off}\n"
            f"  kv_circuit_breaker_ms: 15.0\n"
            f"prefix_affinity_chars: 512\n"
            f"quant_kernel: {json.dumps(winner_quant['kernel_config'])}\n"
        )
        launch_sh = (
            f"#!/usr/bin/env bash\n"
            f"set -euo pipefail\n"
            f"# 1. Launch roofline-router in front of vLLM/SGLang workers\n"
            f"roofline-router \\\n"
            f"  --backends http://worker-0:8001,http://worker-1:8002 \\\n"
            f"  --low-threshold {b_on} --high-threshold {b_off} \\\n"
            f"  --port 8080\n"
        )

    adr_lines = [
        f"# RooflineOS Architecture Decision Record — {name}",
        "",
        f"- **Modality:** `{modality}` · **Model:** `{model_params_b}B` · **Hardware:** `{hw['name']}` × `{num_devices}`",
        f"- **Decode B=1 Roofline Util:** `{roof_b1['utilization_pct']}%` (`{roof_b1['regime']}`, ridge `{roof_b1['ridge_point_flops_per_byte']} FLOPs/B`)",
        f"- **Verdict:** `{verdict}` · **Kill Criterion:** {kill_summary}",
        "",
        "## Compiled End-to-End Stack",
        "",
    ]
    for st in stages:
        adr_lines.append(f"- **{st['stage']}:** `{st['decision']}` — {st['metric']} *(Ref: {st['paper']})*")
    adr_lines.append("")

    b_off = max(2, int(hw["b_spec_off"]))
    b_on = max(1, int(b_off * 0.75))
    if b_on >= b_off:
        b_on = max(1, b_off - 1)

    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "deployment_authorized": False,
        "mission_name": name,
        "modality": modality,
        "hardware_id": hw["id"],
        "hardware_name": hw["name"],
        "hourly_usd_per_device": hw["hourly_usd"],
        "hysteresis": {"b_on": b_on, "b_off": b_off},
        "verdict": verdict,
        "kill_criterion": kill_summary,
        "roofline_b1_util_pct": roof_b1["utilization_pct"],
        "free_kv_or_act_gb": free_kv_or_act_gb,
        "stages": stages,
        "artifacts": {
            "router_yaml": router_yaml,
            "launch_sh": launch_sh,
            "quant_recipe_json": json.dumps(winner_quant["kernel_config"], indent=2),
            "adr_markdown": "\n".join(adr_lines),
        },
    }


def compare_hardware_for_mission(
    *,
    name: str = "Custom Efficient AI Mission",
    modality: str = "llm",
    model_params_b: float = 70.0,
    num_devices: int = 8,
    slo_ttft_ms: float = 500.0,
    slo_tpot_ms: float = 35.0,
    outlier_magnitude_x: float = 50.0,
    target_bits: int = 4,
    context_tokens: int = 131072,
) -> dict[str, Any]:
    """Compile the same mission across all compatible accelerators to rank Pareto winners."""
    from app.config import HARDWARE_CATALOG

    if modality == "edge_mcu":
        target_ids = ["cortex_m7_256kb", "jetson_thor_128gb"]
    else:
        target_ids = [hid for hid in HARDWARE_CATALOG if hid != "cortex_m7_256kb"]

    rows: list[dict[str, Any]] = []
    for hid in target_ids:
        hw = HARDWARE_CATALOG[hid]
        res = compile_mission(
            name=name,
            modality=modality,
            model_params_b=model_params_b,
            hardware_id=hid,
            num_devices=num_devices,
            slo_ttft_ms=slo_ttft_ms,
            slo_tpot_ms=slo_tpot_ms,
            outlier_magnitude_x=outlier_magnitude_x,
            target_bits=target_bits,
            context_tokens=context_tokens,
        )
        rows.append({
            "hardware_id": hid,
            "hardware_name": hw["name"],
            "hbm_gb": hw["hbm_gb"],
            "hourly_fleet_usd": round(hw["hourly_usd"] * num_devices, 3),
            "verdict": res["verdict"],
            "roofline_b1_util_pct": res["roofline_b1_util_pct"],
            "free_kv_or_act_gb": res["free_kv_or_act_gb"],
            "hysteresis": res["hysteresis"],
            "kill_criterion": res["kill_criterion"],
        })

    rows.sort(key=lambda r: (0 if r["verdict"] == "SIMULATED_FEASIBLE" else 1, r["hourly_fleet_usd"]))
    recommended = rows[0]["hardware_id"] if rows else "h100_sxm_80gb"
    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "deployment_authorized": False,
        "mission_name": name,
        "modality": modality,
        "recommended_hardware_id": recommended,
        "candidates": rows,
    }


def build_mission_bundle_zip(compiled: dict[str, Any]) -> bytes:
    """Package simulation-derived plan artifacts into a reviewable ZIP archive."""
    import io
    import zipfile

    buf = io.BytesIO()
    artifacts = compiled["artifacts"]
    readme = (
        f"# RooflineOS Simulated Mission Plan — {compiled['mission_name']}\n\n"
        f"- **Target Hardware:** {compiled['hardware_name']}\n"
        f"- **Modality:** `{compiled['modality']}`\n"
        f"- **Simulated Feasibility:** `{compiled['verdict']}`\n"
        "- **Deployment Authorization:** not granted\n"
        f"- **Kill Criterion:** {compiled['kill_criterion']}\n"
        f"- **Provenance:** `telemetry_mode={compiled['telemetry_mode']}`, `claims_allowed={compiled['claims_allowed']}`\n\n"
        "This archive contains simulation-derived configuration examples. It has not been validated on the named target, and compiling it does not authorize a deployment or production write.\n\n"
        "## Required review before any execution\n\n"
        "Verify a representative workload, named runtime and hardware, quality and SLO limits, resource measurements, identity, tenant scope, canary, rollback, and human approval. Until those gates pass, keep this archive in review and do not run launch.sh against a production service.\n"
    )
    prom_yml = (
        "global:\n"
        "  scrape_interval: 5s\n"
        "scrape_configs:\n"
        "  - job_name: roofline-router\n"
        "    static_configs:\n"
        "      - targets: ['roofline-router:8080']\n"
    )
    grafana_dash = json.dumps(
        {
            "title": f"RooflineOS — {compiled['mission_name']}",
            "schemaVersion": 39,
            "panels": [
                {"id": 1, "type": "stat", "title": "Requests Total", "targets": [{"expr": "roofline_requests_total"}]},
                {"id": 2, "type": "timeseries", "title": "Active Concurrency", "targets": [{"expr": "roofline_active_concurrency"}]},
                {"id": 3, "type": "timeseries", "title": "Speculation Enabled (0/1)", "targets": [{"expr": "roofline_speculation_enabled"}]},
                {"id": 4, "type": "stat", "title": "Prefix Cache Hits", "targets": [{"expr": "roofline_prefix_cache_hits_total"}]},
                {"id": 5, "type": "stat", "title": "Speculation Toggles", "targets": [{"expr": "roofline_speculation_toggles_total"}]},
                {"id": 6, "type": "stat", "title": "Policy Hot-Reloads", "targets": [{"expr": "roofline_policy_reloads_total"}]},
            ],
        },
        indent=2,
    )
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("roofline-router.yaml", artifacts["router_yaml"])
        launch_info = zipfile.ZipInfo("launch.sh")
        launch_info.external_attr = 0o755 << 16
        zf.writestr(launch_info, artifacts["launch_sh"])
        zf.writestr("quant-recipe.json", artifacts["quant_recipe_json"])
        zf.writestr("ADR.md", artifacts["adr_markdown"])
        zf.writestr("README-DEPLOY.md", readme)
        zf.writestr("monitoring/prometheus.yml", prom_yml)
        zf.writestr("monitoring/grafana-dashboard.json", grafana_dash)
    return buf.getvalue()


def build_contract_review_bundle_zip(
    mission: dict[str, Any], evidence_bundles: list[dict[str, Any]], plan: dict[str, Any],
) -> bytes:
    """Build a deterministic, non-executable archive of the exact reviewed contracts."""
    import hashlib
    import io
    import zipfile

    def canonical(value: dict[str, Any]) -> bytes:
        return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")

    files: dict[str, bytes] = {
        "mission-spec.json": canonical(mission),
        "plan-bundle.json": canonical(plan),
    }
    evidence_lineage = []
    for index, evidence in enumerate(sorted(evidence_bundles, key=lambda item: item["id"])):
        raw = canonical(evidence)
        digest = hashlib.sha256(raw).hexdigest()
        path = f"evidence/{index:02d}-{digest[:16]}.json"
        files[path] = raw
        evidence_lineage.append({
            "id": evidence["id"], "path": path,
            "contract_sha256": digest,
            "source_refs": [
                {"source_ref": source.get("source_ref"), "sha256": source.get("sha256")}
                for source in evidence.get("sources", [])
            ],
        })

    files["README-REVIEW.md"] = (
        "# RooflineOS contract review bundle\n\n"
        "This deterministic archive contains the exact source-pinned EvidenceBundle, MissionSpec, "
        "and simulated PlanBundle recorded for review. `package-manifest.json` binds each content "
        "file to a SHA-256 digest and records source lineage.\n\n"
        "This is a review artifact, not an executable deployment package. The plan is simulated; "
        "claims, execution, deployment, and production writes are not authorized. Missing target, "
        "identity, or runtime evidence remains unknown.\n"
    ).encode("utf-8")
    file_hashes = {path: hashlib.sha256(data).hexdigest() for path, data in sorted(files.items())}
    roofline = plan.get("extensions", {}).get("rooflineos", {})
    manifest = {
        "package_type": "rooflineos.contract-review-bundle",
        "package_version": "1.0.0",
        "contents_sha256": file_hashes,
        "lineage": {
            "mission_id": mission["id"],
            "mission_sha256": hashlib.sha256(files["mission-spec.json"]).hexdigest(),
            "plan_id": plan["id"],
            "plan_sha256": hashlib.sha256(files["plan-bundle.json"]).hexdigest(),
            "evidence_bundles": evidence_lineage,
        },
        "provenance": {
            "telemetry_mode": roofline.get("telemetry_mode", "unknown"),
            "evidence_class": "simulated",
            "producer_revision": plan.get("producer", {}).get("revision", "unknown"),
        },
        "authority": {
            "claims_allowed": False,
            "execution_authorized": False,
            "deployment_authorized": False,
            "production_writes_authorized": False,
        },
    }
    files["package-manifest.json"] = canonical(manifest)

    # Store uncompressed entries with a fixed timestamp and mode so repeated exports
    # of the same persisted contracts are byte-for-byte identical.
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(files.items()):
            info = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, data)
    return buffer.getvalue()
