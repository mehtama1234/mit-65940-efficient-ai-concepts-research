# RooflineOS — Backend Architecture, API Contracts & Control-Loop Specification

> **Status:** This file is a target-design reference, not a guarantee that the listed routes, schemas, loops, integrations, or persistence tables exist in the current implementation. The running API and its tests are authoritative. Treat simulated and analytical results as such; current family support is tracked in the [acceptance matrix](../acceptance/platform-family-acceptance-matrix.md). Do not use a planned endpoint or policy to imply execution or production authorization.

## 1. Backend Tech Stack & Directory Layout

* **Runtime:** Python 3.12 · FastAPI · Pydantic v2 · Uvicorn · SQLite (SQLAlchemy 2 / stdlib `sqlite3`, Postgres-compatible DDL) · `pytest` + `httpx`
* **Zero External GPU Dependency:** All core physics, compilers, and diurnal traffic simulations run deterministically on CPU.

```text
platform/backend/
├── pyproject.toml
├── app/
│   ├── main.py                      # FastAPI app, CORS, lifespan, router mounting
│   ├── config.py                    # Hardware catalog (H100, B200, RTX 5090, M4 Max, Jetson Thor, Cortex-M7)
│   ├── db.py                        # SQLite/Postgres schema & run persistence
│   ├── physics/                     # Shared deterministic solvers (mirroring labs/lab01..lab11)
│   │   ├── roofline.py              # Arithmetic intensity, ridge point, FlashAttention HBM traffic
│   │   ├── compression.py           # 2:4 vs CSR sparsity, SmoothQuant/AWQ/SVDQuant/NVFP4 MSE
│   │   ├── edge.py                  # OFA supernet amortization, MCUNetV2 patch SRAM, TinyEngine
│   │   ├── serving.py               # PagedAttention waste, DuoAttention KV, PD & speculation cost model
│   │   └── cluster.py               # 3D DP/TP/PP bubbles, ZeRO-1/2/3, Ring vs PS All-Reduce, QLoRA
│   ├── services/
│   │   ├── regime_controller.py     # bounded policy logic; runtime effects require target-specific acceptance
│   │   ├── quant_compiler.py        # Outlier profiler + recipe ranker + task-eval gatekeeper
│   │   ├── edge_codesigner.py       # (Flash, SRAM, ms, W) constraint solver -> patch schedule
│   │   ├── cluster_planner.py       # Cluster topology -> zero-bubble 3D + ZeRO + MoE plan
│   │   └── knowledge_service.py     # Loads papers/paper-registry.json, mml/*.json, lab results
│   └── routers/
│       ├── serving.py               # /api/v1/serving/* (REST + SSE telemetry stream)
│       ├── quant.py                 # /api/v1/quant/*
│       ├── edge.py                  # /api/v1/edge/*
│       ├── cluster.py               # /api/v1/cluster/*
│       └── knowledge.py             # /api/v1/knowledge/*
└── tests/
    ├── test_physics_invariants.py   # Strict mathematical boundary tests
    ├── test_regime_controller.py    # Hysteresis, anti-thrashing, and goodput/$ tests
    └── test_api_contracts.py        # FastAPI TestClient end-to-end contract tests
```

---

## 2. Core REST & SSE API Contracts

### 2.1 Serving Plane & Regime Controller (`/api/v1/serving/`)
* **Target contract, if implemented:** a simulation route may compare declared configurations over a pinned synthetic workload. Its output is simulated evidence and cannot establish a runtime controller win. A real comparison requires the same representative offered workload on a named, supported runtime, with matched task-quality and SLO gates.
  * **Request (`ServingSimRequest`):**
    ```json
    {
      "hardware_id": "h100_sxm_80gb",
      "num_gpus": 8,
      "model_params_b": 70,
      "slo_ttft_ms": 500,
      "slo_tpot_ms": 40,
      "workload_profile": "mixed_chat_and_coding_agents",
      "kv_block_size": 16,
      "enable_duo_attention": true,
      "retrieval_head_ratio": 0.25
    }
    ```
  * **Response (`ServingSimResponse`):** Returns time-series ticks (concurrency, arithmetic intensity, HBM utilization, P99 TTFT, P99 TPOT, active policy flags) plus summary deltas: `goodput_gain_pct`, `cost_per_million_tokens_usd`, `speculation_active_pct`, `kv_waste_pct`, and `kill_criterion_status`.
* **Target contract, if implemented:** streaming telemetry must identify its source and evidence class per observation. Do not label simulated ticks as live telemetry or expose writes unless the adapter and authorization gates pass.

### 2.2 Precision & Outlier Compiler (`/api/v1/quant/compile`)
* **Request (`QuantCompileRequest`):**
  ```json
  {
    "model_family": "llm_70b",
    "modality": "llm",
    "outlier_magnitude_x": 50.0,
    "target_hardware": "b200_192gb",
    "target_bits": 4,
    "max_task_accuracy_drop_pct": 1.0
  }
  ```
* **Response (`QuantCompileResponse`):** Ranked candidate recipes (`Per-Tensor INT4`, `Per-Group G=16 INT4`, `AWQ W4A16`, `SmoothQuant W4A8`, `SVDQuant W4A4 + r=16`, `NVFP4 16-elem`), each with deterministic MSE, memory footprint GB, decode bandwidth speedup, **Task-Eval Gate (`PASS | WARN | BLOCK`)**, and emitted kernel config JSON.

### 2.3 Edge & Robotics Co-Designer (`/api/v1/edge/synthesize`)
* **Request (`EdgeSynthRequest`):**
  ```json
  {
    "flash_budget_kb": 1024,
    "sram_budget_kb": 256,
    "latency_budget_ms": 50,
    "input_resolution": 224,
    "num_target_devices": 20,
    "enable_patch_inference": true,
    "enable_tinyengine_inplace": true
  }
  ```
* **Response (`EdgeSynthResponse`):** Layer-by-layer peak activation SRAM waterfall (full-frame vs. MCUNetV2 `P×P` patch-sliced), feasibility verdict (`FITS_SRAM`), OFA supernet amortization savings, and TinyEngine AOT memory-buffer schedule.

### 2.4 Cluster & Post-Training Planner (`/api/v1/cluster/plan`)
* **Request (`ClusterPlanRequest`):**
  ```json
  {
    "mode": "pretrain",
    "model_params_b": 70,
    "num_gpus": 64,
    "gpus_per_node": 8,
    "gpu_hbm_gb": 80,
    "intra_node_bw_gbps": 900,
    "inter_node_bw_gbps": 50,
    "microbatches": 48,
    "precision": "block_fp8"
  }
  ```
* **Response (`ClusterPlanResponse`):** Recommended `(dp, tp, pp, zero_stage, collective)` mapping, pipeline bubble `%`, per-GPU HBM breakdown (weights, grads, optimizer, activations), Ring vs. Parameter-Server bandwidth advantage, and for `mode: "posttrain"`, Full FT vs. LoRA vs. QLoRA single-GPU fit analysis.

### 2.5 Knowledge & Provenance Graph (`/api/v1/knowledge/graph`)
* Serves unified JSON combining `papers/paper-registry.json` (21 paper families), `mml/*.json` (11 canonical packets), `data/exports/lab-verification-results.json` (11 Zero-GPU labs), and `vision/products/*.md` so the frontend renders live citations and disproof tests on every panel.

---

## 3. Regime Controller Hysteresis & Safety Invariants

To prevent thrashing in production, `services/regime_controller.py` MUST enforce:
1. **Evidence-derived thresholds:** No universal concurrency, latency, or utilization threshold is assumed. Establish limits for each named runtime, model, hardware target, and workload; record the measurement and falsification test.
2. **Bounded and reversible actions:** A control action must have a hard scope, budget, timeout, audit event, and verified rollback path. Simulation alone cannot enable a live action.
3. **Fail-closed uncertainty:** Unsupported controls, missing identity, stale measurements, and breached limits stop or hold the workflow. Report missing values as `unknown` rather than substituting planning estimates.
4. **Honesty labeling:** Every result states provenance and evidence class. Keep claims and production writes disabled until independent evidence and human review gates pass.

---

## 4. Persistence Schema (SQLite / Postgres)

* `simulation_runs (id, created_at, module, hardware_id, request_json, summary_json, passed_kill_criteria)`
* `regime_events (id, run_id, ts_offset_s, from_policy, to_policy, trigger_metric, reason)`
* `quant_recipes (id, created_at, model_family, winner_method, mse_reduction_x, eval_gate_status, config_json)`
* `edge_builds (id, created_at, sram_budget_kb, peak_sram_kb, patch_grid, fits_sram, schedule_json)`
* `cluster_plans (id, created_at, model_params_b, num_gpus, dp, tp, pp, zero_stage, bubble_pct, hbm_per_gpu_gb)`
