# RooflineOS — Frontend Studio Architecture, UX & Visualization Specification

> **Status:** This is a target UX specification. It does not certify that listed metrics, routes, data, or controls are implemented or live. The product must show the evidence class and provenance of every value; projections remain estimates, simulations remain simulations, and unsupported or missing measurements remain `unknown`. Current support is tracked in the [family acceptance matrix](../acceptance/platform-family-acceptance-matrix.md).

## 1. Frontend Tech Stack & Design Language

* **Stack:** React 18 + TypeScript (strict) + Vite + Tailwind CSS (local build, **zero external CDN dependencies** for fonts, icons, or charts).
* **Visual Language ("Signal Desk Instrument Panel"):**
  - Combines **editorial clarity** (high-contrast typography, generous breathing room, plain-language annotations) with **live hardware telemetry precision** (crisp custom SVG charts, subtle gridlines, semantic color tokens).
  - **Semantic Color System:**
    - Memory-Bound / Warning: Amber-Rust (`#c2410c` / `#f59e0b`)
    - Compute-Bound / Healthy SLO: Emerald (`#059669` / `#10b981`)
    - Hard Ceiling / Crash Boundary (SRAM/HBM Wall): Crimson (`#dc2626`)
    - Light + Dark theme toggle persisted in `localStorage`.
  - **Mandatory Provenance & Honesty Header Bar (Every Workspace):**
    - Badge: a source-specific evidence label such as `ANALYTICAL`, `SIMULATED`, `OPERATOR-SUPPLIED`, `REPLAYED`, or `MEASURED`, plus the source and timestamp. A connection alone does not justify `LIVE` or `MEASURED`.
    - One-click **"Show Governing Equation & Paper"** drawer linking directly to the backing `papers/cards/*.md` and `mml/*.md` packet.
    - Explicit **"Disproof / Kill Criterion"** pill next to every recommended configuration.

---

## 2. Frontend Directory Layout

```text
platform/frontend/
├── package.json
├── vite.config.ts               # Proxies /api/v1/* -> http://localhost:8000
├── src/
│   ├── main.tsx
│   ├── App.tsx                  # Persistent top nav + workspace router + Provenance Drawer
│   ├── api/client.ts            # Typed fetch + EventSource (SSE) hooks
│   ├── types/contracts.ts       # Exact TypeScript mirrors of Pydantic v2 schemas
│   ├── components/
│   │   ├── ProvenanceBar.tsx    # Mode badge + Governing Equation + Kill Criterion pill
│   │   ├── RooflineChart.tsx    # Interactive log-log SVG Roofline plot with live workload dot
│   │   ├── KvBlockHeatmap.tsx   # Visual 64-slot contiguous vs PagedAttention block grid
│   │   ├── SramWaterfall.tsx    # Layer-by-layer bar chart with red 256 KB SRAM ceiling line
│   │   ├── OutlierHistogram.tsx # 256-channel activation magnitude plot + SmoothQuant alpha slider
│   │   └── ClusterTopology.tsx  # Intra-node NVLink vs inter-node Ethernet + pipeline bubble SVG
│   └── workspaces/
│       ├── MissionControl.tsx   # Workspace 1: Live Roofline Radar + Goodput/$ Comparison
│       ├── ElasticServe.tsx     # Workspace 2: Diurnal Traffic Replay + Regime Controller
│       ├── BitSmith.tsx         # Workspace 3: Outlier Profiler & QuantOps Compiler
│       ├── TinyForge.tsx        # Workspace 4: Edge/MCU Constraint Slicer & SRAM Waterfall
│       ├── ClusterCoPilot.tsx   # Workspace 5: 3D/ZeRO/MoE Topology & QLoRA Planner
│       └── KnowledgeGraph.tsx   # Workspace 6: Papers -> MML -> Labs -> Products Explorer
```

---

## 3. Workspace-by-Workspace Interactive Specification

### Workspace 1: Mission Control (Executive & Systems Radar)
* **Hero KPI Strip:** Show task success, latency and throughput objectives, resource use, and spend or energy when those values are available and source-pinned. Distinguish measured results from estimates; display missing measures as `unknown`. Do not imply a target gain before it is demonstrated.
* **Flagship Visualization:** Interactive log-log **Roofline SVG** (`FLOPs/Byte` vs `TFLOP/s`) plotting H100 / Blackwell ceilings with animated workload dots for `Decode B=1`, `Prefill B=512`, `FlashAttention`, and `Current Live Batch`.
* **Quick-Jump Cards:** One-click doors into all 5 North-Star Product workspaces.

### Workspace 2: ElasticServe (Regime-Aware Serving Plane)
* **Controls:** Hardware selector (`H100`, `B200`, `RTX 5090`), GPU count, Model size, TTFT/TPOT SLO sliders, `Enable Regime Auto-Switch` toggle, `Play / Pause Diurnal 24h Replay` (via `GET /api/v1/serving/stream` SSE).
* **Visualizations:**
  1. Compare named static and adaptive plans on the same pinned workload and target; display confidence, quality outcomes, latency/throughput distributions, and resource data. Do not encode a universal threshold or winner in the chart.
  2. Show KV allocation and fragmentation only when measured or explicitly simulated, with the source and assumptions attached to each value.
  3. For an implemented controller, show timestamped actions, triggering observations, authorization, budget use, and rollback state. Label replayed or simulated events clearly.

### Workspace 3: BitSmith (Precision & Outlier Compiler)
* **Controls:** Modality (`LLM`, `VLM`, `Diffusion`), Outlier spike multiplier (`1×` to `100×`), Target bits (`INT8`, `INT4`, `NVFP4`, `W4A4 SVDQuant`), SmoothQuant `α` slider (`0.0` to `1.0`).
* **Visualizations:**
  1. **Outlier Channel Histogram** showing the 1% extreme spikes before and after SmoothQuant migration.
  2. **Synthetic Recipe Comparison** with synthetic tensor MSE and explicitly labeled memory/bandwidth estimates plus a recipe configuration. This view does not infer task quality. Show a task-quality gate only after the pinned baseline and candidate have both run on a named target; otherwise show `unknown`.

### Workspace 4: TinyForge (Edge & Robotics Studio)
* **Controls:** Sliders for `Flash Budget (KB)`, `SRAM Budget (KB)`, `Latency Cap (ms)`, `Input Resolution`, `Target Device Count`, and toggles for `MCUNetV2 Patch Inference` and `TinyEngine In-Place Depthwise`.
* **Visualizations:**
  1. **Peak-Activation SRAM Waterfall Chart** against the selected target's declared capacity; display `FITS` only when the plan and measurement are tied to a named target and the assumptions are explicit.
  2. **OFA Amortization Card** showing training GPU-hours saved across `N` target edge devices.

### Workspace 5: ClusterCoPilot (Distributed Training & PEFT Autopilot)
* **Controls:** Mode (`Pretrain 3D+ZeRO+FP8` vs `Enterprise Post-Train QLoRA`), Model size (`7B`–`405B`), GPU count (`1`–`512`), NVLink domain size, inter-node bandwidth, microbatch count `m`.
* **Visualizations:**
  1. **3D Topology & Pipeline Bubble SVG** showing the selected topology and marking analytical estimates separately from runtime observations.
  2. **Per-GPU HBM Breakdown Bar** for a named model, recipe, and target. A planner estimate is a feasibility hypothesis; only a bounded target run can verify fit.

### Workspace 6: Knowledge & Provenance Graph
* Filterable explorer connecting all **21 Paper Families** → **11 MML Plain-Language Packets** → **11 Zero-GPU Labs** → **5 North-Star Products**, with an inline **Recall-First Transfer Quiz** drawer.
