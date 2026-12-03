#!/usr/bin/env python3
"""Run all 12 deterministic Zero-GPU verification labs and write data/exports/lab-verification-results.json."""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs"))

LAB_MODULES = [
    "lab01_roofline_io_aware_gpu_execution",
    "lab02_pruning_and_hardware_sparsity",
    "lab03_quantization_granularity_and_qat",
    "lab04_hardware_aware_nas_and_tinyml_sram",
    "lab05_llm_outlier_quantization_and_kv_paging",
    "lab06_llm_post_training_and_peft_adaptation",
    "lab07_long_context_attention_sinks_and_lserve",
    "lab08_efficient_vits_diffusion_and_distributed_training",
    "lab09_knowledge_distillation_and_netaug",
    "lab10_efficient_vits_and_visual_autoregression",
    "lab11_distributed_training_and_zero_fsdp",
    "lab12_production_serving_and_distributed_training_ii",
]


def main() -> int:
    results = []
    for mod_name in LAB_MODULES:
        mod = importlib.import_module(mod_name)
        res = mod.simulate()
        for key in ("lab_id", "topic", "fundamental_limit", "metrics", "takeaway"):
            assert key in res, f"{mod_name} missing required key: {key}"
        results.append(res)
        print(f"PASS {res['lab_id']}: {res['takeaway']}")

    out_path = ROOT / "data" / "exports" / "lab-verification-results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "domain_id": "mit-65940-efficient-ai-concepts-research",
        "labs_passed": len(results),
        "labs_total": len(LAB_MODULES),
        "labs": results,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nALL {len(results)}/{len(LAB_MODULES)} ZERO-GPU LABS PASSED -> {out_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
