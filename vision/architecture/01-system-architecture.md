# RooflineOS — Unified Platform System Architecture (Frontend + Backend + Control Plane)

> **Visionary Thesis:** AI infrastructure is transitioning from *static checkpoint deployment* to a **Closed-Loop, Physics-Aware Operating System**. Because raw compute (FLOPs) scales faster than HBM bandwidth, SRAM capacity, and inter-node wires, every winning AI product in 2026–2028 treats **model precision, attention/KV sparsity, architecture slicing, and hardware scheduling** as one continuously co-optimized stack.

---

## 1. End-to-End Platform Topology

```mermaid
flowchart TB
  subgraph FE["Layer A · Frontend Studio (React + TypeScript + Live SVG Telemetry)"]
    W1["1. Mission Control\n(Live Roofline Radar + Goodput/$)"]
    W2["2. ElasticServe\n(PD Pool Splitter + KV Block Map + Speculation)"]
    W3["3. BitSmith QuantOps\n(Outlier Profiler + SmoothQuant/AWQ/SVDQuant)"]
    W4["4. TinyForge Edge\n(OFA Slicer + MCUNetV2 SRAM Waterfall)"]
    W5["5. ClusterCoPilot\n(3D DP/TP/PP + ZeRO + DeepEP + QLoRA)"]
    W6["6. Knowledge Graph\n(21 Papers -> 11 MML -> 11 Labs -> Live Knobs)"]
  end

  subgraph BE["Layer B · Backend Control & Compilation Plane (FastAPI + Python 3.12)"]
    API["REST + SSE API Gateway (/api/v1/*)"]
    RC["Regime Controller\n(100ms Hysteresis Loop)"]
    QC["QuantOps Compiler\n(Outlier + Task-Eval Gate)"]
    EC["Edge Co-Designer\n(OFA + Patch SRAM + AOT)"]
    VE["Visual/Video Planner\n(DC-AE + SANA + Radial)"]
    CP["Cluster & PEFT Planner\n(3D + ZeRO + All-Reduce)"]
    PK["Shared Physics Kernel\n(Parameterized labs/lab01..lab11)"]
    DB[("SQLite / Postgres\n(Runs, Recipes, Eval Gates)")]
  end

  subgraph EX["Layer C · Execution & Telemetry Adapters"]
    SIM["Deterministic Zero-GPU SimAdapter\n(Diurnal Chat, Agent, Robotics Traces)"]
    LIVE["Optional LiveAdapter\n(vLLM / SGLang / NVML / Prometheus)"]
  end

  FE <-->|"REST JSON + 10Hz SSE"| API
  API --> RC & QC & EC & VE & CP
  RC & QC & EC & VE & CP --> PK
  API <--> DB
  RC <--> SIM
  RC -.->|"Production Hook"| LIVE
```

---

## 2. How the Five North-Star Products Share One Core Engine

Rather than building five disconnected point tools, RooflineOS unifies them around **three shared primitives**:

1. **The Physics Kernel (`physics_kernel`):**
   - Parameterizes every verified equation from MIT 6.5940 (`labs/lab01`–`lab11`): Roofline ridge point `I_ridge = P_peak / B_HBM`, FlashAttention SRAM tiling traffic, 2:4 vs. CSR sparsity overhead, per-group/SmoothQuant/AWQ/SVDQuant MSE, MCUNetV2 patch-based peak SRAM, PagedAttention fragmentation, QLoRA `0.63P` state math, DuoAttention `ρ S_ctx + (1-ρ)(S_sink + S_win)`, DC-AE `r^4` token reduction, Ring vs. Recursive-Halving All-Reduce, ZeRO `16P/N`, and pipeline bubble `(p-1)/(m+p-1)`.
   - Every frontend slider and every backend control decision queries this exact same deterministic kernel—guaranteeing **zero divergence** between documentation, simulation, and production policy.

2. **The Closed-Loop Regime Controller (`regime_controller`):**
   - Continuously observes live workload regime: `(batch_concurrency, prompt_len, output_len, prefix_hit_rate, p99_ttft_ms, p99_tpot_ms, hbm_util_pct)`.
   - Evaluates the workload's live position against hardware boundaries and emits **safe, hysteresis-guarded actions**:
     - **Speculation Guard:** Enable MTP/EAGLE-3/DFlash *only* while `batch_concurrency < B_ridge_spec` (memory-bound regime, 1.5×–4× gain); automatically disable when compute saturates (`batch >= 32`, preventing 0.5×–0.6× regressions).
     - **PD Disaggregation Guard:** Split GPU pool into `N_prefill` + `N_decode` *only* above the RPS and prompt-length crossover where prefill interference exceeds KV-transfer network cost.
     - **Long-Context KV Guard:** Activate DuoAttention/LServe streaming-head compression when active KV footprint crosses `80%` HBM utilization.

3. **The Provenance & Disproof Registry (`knowledge_service`):**
   - Binds every platform recommendation directly to its backing paper (`papers/paper-registry.json`), plain-language Why-Ladder explanation (`mml/*.json`), and explicit **Kill / Disproof Criterion**, so engineers can inspect *why* the system recommended a change and *what measurement would falsify it*.

---

## 3. Dual-Mode Execution (Zero-GPU Local First → Production Ready)

* **Mode 1 — Deterministic Zero-GPU Studio (Default for Codex Build & Local Dev):**
  - Runs 100% locally on any CPU laptop with zero GPU required.
  - Uses `SimAdapter` to replay realistic 24-hour diurnal traffic curves (quiet morning single-user coding → midday high-concurrency enterprise chat → evening long-context agent bursts) so users can visually watch the Regime Controller beat static vLLM/SGLang configurations in real time.
* **Mode 2 — Production Telemetry & Control Plane (Pluggable Adapter):**
  - Swaps `SimAdapter` for `LiveAdapter` polling Prometheus/DCGM (`vllm:num_requests_running`, `vllm:gpu_cache_usage_perc`, `sglang:cache_hit_rate`, `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE`) and issuing non-disruptive routing/config updates via SGLang/vLLM/NVIDIA Dynamo admin APIs.
