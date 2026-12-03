# Platform Visionary: Memory-First, Regime-Aware Efficient AI Computing

> **Current execution north star:** [RooflineOS + Frontier Signal Atlas: Closed-Loop Control Plane](rooflineos-frontier-closed-loop-control-plane.md). This document records the product engines; the linked plan defines the evidence boundary, verified repository state, operating model, phases, and release conditions.

## 1. The First-Principles North Star Thesis

Across all 19 lectures of MIT 6.5940 (Fall 2026) and all 9 Efficient ML frontier trends in `frontier-signal-atlas`, one physical reality governs every system from a 256 KB microcontroller to a 10,000-GPU Blackwell cluster:

> **Compute (FLOPs) is abundant; data movement (`waiting_or_movement`), numeric information density (`information`), fixed memory ceilings (`boundary_constraint`), and SLO goodput mismatch (`incentive_or_proxy_gap`) are the true walls.**

Therefore, the winning AI platform of 2026–2028 does **not** treat a neural network as a static FP16 checkpoint dropped onto generic hardware. Instead, it acts as a **unified co-optimization operating system** spanning four composable engines:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│             UNIFIED EFFICIENT AI PLATFORM ("NORTH STAR")                │
├──────────────────────────────┬──────────────────────────────────────────┤
│  1. REGIME-AWARE SERVING     │  2. PRECISION & OUTLIER COMPILER         │
│  • Auto-toggled PD + MTP     │  • SmoothQuant / AWQ / SVDQuant / NVFP4  │
│  • Paged + DuoAttention KV   │  • Task-Eval Guarded Kernel Emission     │
├──────────────────────────────┼──────────────────────────────────────────┤
│  3. EDGE & ROBOTICS STUDIO   │  4. REAL-TIME VISUAL & VIDEO ENGINE      │
│  • OFA + TinyNAS + MCUNetV2  │  • DC-AE 32x + SANA Linear Attention     │
│  • TinyEngine AOT Codegen    │  • Sparse VideoGen + Radial + VAR/HART   │
├──────────────────────────────┴──────────────────────────────────────────┤
│  5. CLUSTER & POST-TRAINING AUTOPILOT                                   │
│  • Zero-Bubble 3D + ZeRO/FSDP + DeepEP MoE + Block-FP8 + Multi-QLoRA    │
└─────────────────────────────────────────────────────────────────────────┘
```

## 2. Strategic Compass: Hyperscalers vs. Open Source vs. Wedge Startups

| Layer | Where Hyperscalers / Chip Vendors Win | Where Open-Source Wins | Where Focused Wedge Startups Win |
| :--- | :--- | :--- | :--- |
| **Serving Plane** | Custom NVLink rack fabrics (NVIDIA Dynamo, TPU pods) | Base engines (vLLM, SGLang, llama.cpp) | **Regime-aware control planes** that auto-toggle speculation, PD disaggregation, and prefix routing by live traffic to guarantee **Goodput/$**. |
| **Quantization / Kernels** | Native silicon formats (Blackwell NVFP4, CUTLASS) | Post-training toolkits (AWQ, SmoothQuant, Triton) | **Accuracy-guaranteed QuantOps** validating task-level reasoning/agent fidelity (not just perplexity) across heterogeneous fleets. |
| **Extreme Edge / Robotics** | Reference SDKs (Jetson / Apple MLX) | TFLite Micro, ONNX Runtime | **Vertical robotics/wearable compilers** turning `(Flash, SRAM, ms, W)` specs into zero-overhead AOT binaries (MCUNetV2 + TinyEngine). |
| **Visual / Video Gen** | Frontier foundation models | ComfyUI, Diffusers, Nunchaku/SVDQuant | **Sub-second interactive local visual/world-model engines** (DC-AE + SANA + Radial Attention) embedded in creative & robotics loops. |
| **Training & Post-Training** | 100k-GPU pretraining clusters | Megatron, FSDP, DeepEP | **Multi-tenant enterprise QLoRA / RLVR autopilot** adapting open models at 10× lower GPU cost with automatic topology mapping. |

## 3. The Five North-Star Product Blueprints

1. [`01-regime-aware-serving-plane.md`](products/01-regime-aware-serving-plane.md) *(Flagship Wedge 1)* — Auto-switching PD disaggregation, MTP/EAGLE-3 speculation & LServe long-context KV.
2. [`02-precision-outlier-compiler.md`](products/02-precision-outlier-compiler.md) *(Flagship Wedge 2)* — Outlier-aware W4A8/W4A4/NVFP4 compiler guarded by task-level evals.
3. [`03-edge-robotics-tinyforge.md`](products/03-edge-robotics-tinyforge.md) — Hardware-co-designed OFA + MCUNetV2 + TinyEngine compiler for MCUs, drones & robotics.
4. [`04-realtime-visual-video-engine.md`](products/04-realtime-visual-video-engine.md) — Interactive 4K/video synthesis via DC-AE, SANA, Radial Attention & SVDQuant.
5. [`05-cluster-and-peft-autopilot.md`](products/05-cluster-and-peft-autopilot.md) — Topology-aware 3D/MoE/FP8 planner + multi-tenant QLoRA/RLVR adaptation.

## 4. Full-Stack System Design & Codex Build Handoff (`RooflineOS`)

- **End-to-End Platform Architecture:** [`architecture/01-system-architecture.md`](architecture/01-system-architecture.md)
- **Backend API, Control Loop & DB Spec:** [`architecture/02-backend-spec.md`](architecture/02-backend-spec.md)
- **Frontend 6-Workspace Studio & SVG Spec:** [`architecture/03-frontend-spec.md`](architecture/03-frontend-spec.md)
- **Codex Build Handoff & Acceptance Tests:** [`CODEX_HANDOFF.md`](CODEX_HANDOFF.md)

