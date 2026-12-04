# RooflineOS — Unified Platform System Architecture (Frontend + Backend + Control Plane)

> **Visionary Thesis:** Build a **Closed-Loop AI Systems Operating Platform** that helps teams choose, verify, and improve systems against declared task, resource, reliability, privacy, and hardware constraints. Co-optimizing model precision, memory, serving, and topology is a product direction to validate workload by workload, not a universal or measured claim.

> **Status and truth boundary:** This is a target architecture. It is not a description of currently available production controls. See the [platform north star](../platform-north-star.md) and [family acceptance matrix](../acceptance/platform-family-acceptance-matrix.md) for implemented boundaries and evidence status. A simulation, planner response, or UI visualization must remain labeled as such; missing identity, runtime, and hardware evidence stays `unknown` and cannot authorize deployment.

---

## 1. Target End-to-End Platform Topology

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
    RC["Serving Policy\n(verified per runtime and workload)"]
    QC["QuantOps Compiler\n(Outlier + Task-Eval Gate)"]
    EC["Edge Co-Designer\n(OFA + Patch SRAM + AOT)"]
    VE["Visual/Video Planner\n(DC-AE + SANA + Radial)"]
    CP["Cluster & PEFT Planner\n(3D + ZeRO + All-Reduce)"]
    PK["Shared Physics Kernel\n(Parameterized labs/lab01..lab11)"]
    DB[("SQLite / Postgres\n(Runs, Recipes, Eval Gates)")]
  end

  subgraph EX["Layer C · Execution & Telemetry Adapters"]
    SIM["Deterministic Zero-GPU SimAdapter\n(Diurnal Chat, Agent, Robotics Traces)"]
    LIVE["Future named adapters\n(capability and identity gated)"]
  end

  FE <-->|"REST JSON + 10Hz SSE"| API
  API --> RC & QC & EC & VE & CP
  RC & QC & EC & VE & CP --> PK
  API <--> DB
  RC <--> SIM
  RC -.->|"only after target-specific acceptance and approval"| LIVE
```

---

## 2. How the Five North-Star Products Share One Core Engine

Rather than building five disconnected point tools, RooflineOS unifies them around **three shared primitives**:

1. **The Physics Kernel (`physics_kernel`) — target shared primitive:**
   - Parameterizes every verified equation from MIT 6.5940 (`labs/lab01`–`lab11`): Roofline ridge point `I_ridge = P_peak / B_HBM`, FlashAttention SRAM tiling traffic, 2:4 vs. CSR sparsity overhead, per-group/SmoothQuant/AWQ/SVDQuant MSE, MCUNetV2 patch-based peak SRAM, PagedAttention fragmentation, QLoRA `0.63P` state math, DuoAttention `ρ S_ctx + (1-ρ)(S_sink + S_win)`, DC-AE `r^4` token reduction, Ring vs. Recursive-Halving All-Reduce, ZeRO `16P/N`, and pipeline bubble `(p-1)/(m+p-1)`.
   - Where a shared equation is implemented, the frontend and backend should use the same versioned definition or tested contract. This reduces drift; it does not prove that a simulation matches a runtime or that a policy is safe in production.

2. **The Closed-Loop Regime Controller (`regime_controller`) — target capability:**
   - Continuously observes live workload regime: `(batch_concurrency, prompt_len, output_len, prefix_hit_rate, p99_ttft_ms, p99_tpot_ms, hbm_util_pct)`.
   - Any action must be derived from a named target's verified capabilities, constrained by explicit limits, and reversible. Thresholds and policy benefits must be established with preregistered workload-matched comparisons against strong static baselines. The mock policy comparison currently documented in the acceptance matrix does not demonstrate a production controller win.

3. **The Provenance & Disproof Registry (`knowledge_service`) — shared contract:**
   - The target is to bind each evidence-backed recommendation to its source, plain-language explanation, uncertainty, and explicit **disproof test**, so engineers can inspect why it was proposed and what measurement would falsify it.

---

## 3. Local Exploration and Target Runtime Operation

* **Mode 1 — Local analytical and simulated workflows:** CPU-only planning and deterministic simulations can support exploration. Their workload realism and conclusions must be labeled and validated; they do not establish runtime support or prove superiority over a serving baseline.
* **Mode 2 — Named runtime adapters (future, target-specific):** Telemetry reads and control writes require an explicit adapter capability contract, verified service and target identity, scoped credentials, budgets, audit, monitoring, canary and rollback procedures, and human approval at the required risk tier. A connected Prometheus endpoint or compatible API alone does not establish production readiness.
