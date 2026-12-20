---
marp: true
theme: default
paginate: true
title: "RooflineOS Hardware-Track Keynote Deck"
description: "First-principles memory wall, 5 hardware families, fail-closed governance, and provenance boundaries (claims_allowed: false)."
---

# RooflineOS: Hardware-Track Keynote
### First-Principles Physics & Fail-Closed Control for Efficient AI

- **Status:** `review_status: "draft_awaiting_meaning_review"`
- **Governance:** `claims_allowed: false` · `execution_authorized: false`
- **Core Idea:** Stop guessing with hype; measure every AI workload against memory movement, hard capacity walls, and auditable rollback gates.

<!--
Speaker Notes:
Open by setting the honesty boundary immediately: this keynote presents RooflineOS's deterministic physics models, 5 hardware family compilers, and fail-closed governance contracts. No fabricated GPU benchmarks are shown, and `claims_allowed: false` stays enforced until external hardware and human review gates clear.
-->

---

# The Memory Wall in Everyday Words

**Five ordinary words:** `kitchen`, `counter`, `pantry`, `cart`, `chef`.

- Fast accelerators are **chefs** with huge chopping speed (`989.0`–`2250.0` TFLOP/s).
- Model weights sit in the **pantry** (off-chip HBM: `3.35`–`8.0` TB/s).
- Single-token decode hauls the whole pantry on a narrow **cart** just to do tiny math at the **counter**.
- **Answer-changing condition:** Batching or multi-token verification raises work per byte until you cross the **ridge point** (`295.22` FLOP/B on H100).

<!--
Speaker Notes:
Walk the audience through the kitchen analogy before showing any math. Emphasize what the analogy does not preserve: real chips have multi-tier caches, warp scheduling, and inter-node fabric limits. Point out that H100 single-token FP16 decode uses only 0.34% of peak compute analytically.
-->

---

# 2.5D Roofline Diagram Spec & Pinned Catalog

```text
  Achieved TFLOP/s (log)
    ^
    |  B200 Roof (2250.0 TF)         ______________________  <- Compute-Bound
    |                           /  Ridge = 281.25 FLOP/B
    |  H100 Roof (989.0 TF)      /   ______________________
    |                       /   /  Ridge = 295.22 FLOP/B
    |  Memory-Bound        /   /
    |  Slope = HBM BW     /   /   [B=1 Decode sits left of ridge]
    |  (3.35 - 8.0 TB/s) /   /    [Prefill & High-B sit right of ridge]
    +--------------------------------------------------------------->
                          Arithmetic Intensity (FLOPs / Byte, log)
```

- **Catalog targets:** `h100_sxm_80gb`, `b200_192gb`, `rtx_5090_32gb`, `apple_m4_max_128gb`, `jetson_thor_128gb`, `cortex_m7_256kb`.
- **2.5D Z-axis layer:** Overlay `HBM Capacity (GB)` and `NVLink / Inter-Node BW` to show when capacity or rack fabric caps performance before FLOPs.

<!--
Speaker Notes:
Explain the 2.5D roofline diagram spec: X-axis is arithmetic intensity (FLOPs/byte), Y-axis is achieved TFLOP/s, and the Z-depth plane tracks hard capacity walls (such as 80 GB HBM or 256 KB MCU SRAM) and interconnect ratios. Every number comes directly from `platform/backend/app/config.py`.
-->

---

# Family 1 · `ElasticServe` (Serving)

- **Contract:** `rooflineos.serving.v1`
- **What changed:** Block-paged KV (`block_size=16`), DuoAttention head split, Prefill/Decode disaggregation, hysteresis-gated speculation (`b_spec_off=24` H100 / `28` B200).
- **Why it helps:** Cuts contiguous KV waste, isolates long prompts from active decode, and turns off draft tokens once batch concurrency hits the compute roof.
- **Fundamental limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Fixed speculation ON vs hysteresis across `B < b_spec_off` and `B >= b_spec_off` on a named GPU trace.

<!--
Speaker Notes:
Highlight why static speculation breaks under diurnal traffic bursts: below `b_spec_off`, extra draft tokens ride free on unused compute; above `b_spec_off`, verifying rejected drafts slows every user down.
-->

---

# Family 2 · `BitSmith` (Quantization)

- **Contract:** `rooflineos.precision.v1`
- **What changed:** SmoothQuant migration, AWQ W4A16 (salient 1%), SVDQuant W4A4 + rank-16 FP16 branch, NVFP4 (`16`-elem microscaling + FP8 scales), `2:4` structured sparsity vs CSR.
- **Why it helps:** Isolates 50x activation outlier channels so low-bit quantization cuts weight bytes moved per token without crushing normal weights to zero.
- **Fundamental limit:** `information` & `waiting_or_movement`.
- **Honest boundary:** Local profiler ranks synthetic tensor MSE only (`task_quality_evaluated: false`, `claims_allowed: false`).

<!--
Speaker Notes:
Be explicit about the BitSmith claim boundary documented in the repository: synthetic MSE is a deterministic physics proxy, never a substitute for compiling a full-precision FP16/BF16 checkpoint (never pre-quantized GGUF) and measuring held-out task retention on a named accelerator.
-->

---

# Family 3 · `TinyForge` (Edge/MCU)

- **Contract:** `rooflineos.edge.v1`
- **Target envelope:** `ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash)` (`256 KB` SRAM / `1 MB` Flash) and `NVIDIA Jetson Thor (128 GB)`.
- **What changed:** MCUNetV2 `4x4` patch-based early-layer scheduling, TinyEngine AOT in-place depthwise codegen, OFA supernet amortization.
- **Why it helps:** Early convolutional activation maps overflow `256 KB` SRAM even when weights fit in Flash; patching and in-place reuse keep peak working memory inside SRAM.
- **Fundamental limit:** `boundary_constraint` (hard OOM crash on bare-metal MCU).

<!--
Speaker Notes:
Contrast GPU slowdowns with MCU hard walls: on a 256 KB Cortex-M7, exceeding peak SRAM does not slow down inference—it fails to run at all. Patch inference trades a small recompute overlap at patch borders to fit peak activations inside SRAM.
-->

---

# Family 4 · `ClusterCoPilot` (Cluster)

- **Contract:** `rooflineos.training.v1`
- **What changed:** Intra-node NVLink Tensor Parallelism (`900.0`–`1800.0` GB/s), inter-node Pipeline Parallelism + ZeRO-3/FSDP (`50` GB/s), Ring All-Reduce, and single-GPU QLoRA (4-bit NF4 + rank-16 BF16).
- **Why it helps:** Keeps frequent tensor all-reduces inside fast NVLink domains (18x–36x faster than cross-node links) while sharding `16 * params_b` GB optimizer states across GPUs.
- **Fundamental limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Bounded baseline vs candidate multi-node job checking step time, convergence, and checkpoint recovery.

<!--
Speaker Notes:
Emphasize the interconnect ratio: placing Tensor Parallelism across slow inter-node links stalls every layer. ClusterCoPilot enforces NVLink-local TP and shards optimizer state to fit per-GPU HBM.
-->

---

# Family 5 · `FastGen` (Visual)

- **Contract:** `rooflineos.visual.v1`
- **What changed:** DC-AE `32x`/`64x` spatial compression vs `8x` VAE, SANA ReLU Linear Attention `O(N*d)`, Radial Attention `O(N log N)` for video, VAR/HART 10-scale pyramid, SVDQuant W4A4 VRAM reduction.
- **Why it helps:** `32x` compression cuts latent tokens `16x` and quadratic attention pairs `256x`, bringing high-resolution generation within consumer `rtx_5090_32gb` (`32 GB`) VRAM envelopes.
- **Fundamental limit:** `waiting_or_movement`.
- **Disproof test:** Matched baseline vs candidate latency/VRAM plus blind human perceptual review with disagreement logged.

<!--
Speaker Notes:
Point out that visual speedups without blind perceptual evaluation are meaningless. FastGen's acceptance contract requires a pinned clip set, a blind perceptual rubric, and recorded human disagreement before any quality claim is allowed.
-->

---

# Fail-Closed Preflight, Canary Rollback & Cross-Plane Wire

- **Preflight Gate (`production_preflight.py`):** 5 shared governance controls + 2 family controls (7 checks). Any missing control outputs `BLOCKED_FOR_PRODUCTION_ACCEPTANCE` with `claims_allowed: false`.
- **Governed Canary (`router_fleet.py`):** Pre-change snapshot -> candidate apply -> `/admin/status` + Prometheus `/metrics` latency check -> automatic rollback on any breach.
- **Cross-Plane Contracts:**
  - Atlas -> RooflineOS: `/?handoff_b64=<MissionSpec>` (SHA-256 source pinned)
  - RooflineOS -> Atlas: `/blind?drift_b64=<DriftProposal>` (blind curator review)

<!--
Speaker Notes:
Explain how the two repositories close the loop safely: Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends drift proposals back to Atlas via `?drift_b64=`. Neither plane can auto-promote claims.
-->

---

# What This Deck Does Not Show (`claims_allowed: false`)

This deck presents **analytical physics models and governance contracts**—not measured production hardware benchmarks.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live GPU, MCU serial board, visual runtime, or multi-node cluster is attached in the local sandbox.
2. **`HOLD` Gate 2 — Production Auth & Signing:** No production IdP/JWKS issuer, governed asymmetric report signing keys, or HTTPS CSRF secret is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind perceptual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing scientific discipline: RooflineOS is built to make hardware bottlenecks legible and rollouts fail-closed, while refusing to overclaim before external silicon, production credentials, and independent human reviewers close all three HOLD gates.
-->
