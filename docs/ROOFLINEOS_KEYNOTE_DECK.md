---
marp: true
theme: default
paginate: true
title: "RooflineOS Hardware-Track Keynote Deck"
description: "First-principles memory wall, 5 hardware families, fail-closed governance, and provenance boundaries (claims_allowed: false)."
---

# RooflineOS: Hardware-Track Keynote
### First-Principles Chip Physics & Fail-Closed Control for Efficient AI

- **Status:** `review_status: "draft_awaiting_meaning_review"`
- **Governance:** `claims_allowed: false` · `execution_authorized: false`
- **Core Idea:** Measure every AI workload against real memory wires, hard memory capacity walls, and automatic rollback gates.

<!--
Speaker Notes:
Start by stating the honesty boundary clearly. This deck presents deterministic chip physics models, five hardware family planners, and fail-closed governance contracts. No fabricated GPU benchmarks are shown, and `claims_allowed: false` stays locked until external hardware and human review gates clear.
-->

---

# The Memory Wall: Real Wires vs. Real Math Units

- A GPU chip multiplies numbers (`989.0`–`2250.0` TFLOP/s) far faster than memory wires carry bytes (`3.35`–`8.0` TB/s).
- Writing one word at a time reads billions of stored model weights from main memory just to do tiny math on one word.
- Result on `h100_sxm_80gb`: math units use only **0.34%** of peak speed and sit idle **99.66%** of the time waiting for bytes.
- **What flips the limit:** Grouping many users or checking several guessed words per memory read raises math per byte past the balance point (**ridge point**: `295.22` FLOP/B on H100).

<!--
Speaker Notes:
Explain the physical chip directly with zero metaphors. Model weights sit in off-chip HBM memory, while math happens in on-chip tensor cores. Single-word generation moves huge byte volumes per math operation, leaving the math units waiting on memory wires 99%+ of the time until batching crosses the ridge point.
-->

---

# 2.5D Roofline Diagram Spec & Pinned Catalog

```text
  Achieved TFLOP/s (log)
    ^
    |  B200 Roof (2250.0 TF)         ______________________  <- Math-Bound
    |                           /  Ridge = 281.25 FLOP/B
    |  H100 Roof (989.0 TF)      /   ______________________
    |                       /   /  Ridge = 295.22 FLOP/B
    |  Memory-Wire-Bound   /   /
    |  Slope = HBM BW     /   /   [B=1 Word Write sits left of ridge]
    |  (3.35 - 8.0 TB/s) /   /    [Prompt Read & High-B sit right of ridge]
    +--------------------------------------------------------------->
                          Math Operations per Byte Moved (FLOPs / Byte, log)
```

- **Catalog targets:** `h100_sxm_80gb`, `b200_192gb`, `rtx_5090_32gb`, `apple_m4_max_128gb`, `jetson_thor_128gb`, `cortex_m7_256kb`.
- **2.5D Z-axis layer:** Tracks hard memory size (`GB` or `KB`) and chip-to-chip cable speed (`GB/s`) to show when capacity or cables cap speed before math units do.

<!--
Speaker Notes:
Walk through the 2.5D roofline diagram spec. The horizontal axis is math operations done per byte moved, the vertical axis is achieved math speed, and the depth layer tracks hard memory capacity walls (such as 80 GB HBM or 256 KB MCU SRAM) and cross-chip wire speed. Every number comes straight from `platform/backend/app/config.py`.
-->

---

# Family 1 · `ElasticServe` (Serving)

- **Contract:** `rooflineos.serving.v1`
- **Problem & why it is hard:** Reserved memory blocks waste RAM, long prompts freeze active word writers, and busy traffic flips the chip from wire-bound to math-bound.
- **Physical change:** Split conversation memory into 16-token blocks (block-paged KV), trim local attention history (DuoAttention), separate prompt reading from word writing (PD disaggregation), and shut off extra word guessing once batch size reaches the cutoff (`b_spec_off=24` H100 / `28` B200, hysteresis-gated speculative decoding).
- **Limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Compare always-on guessing vs cutoff-gated guessing below and above `b_spec_off` on a pinned GPU trace.

<!--
Speaker Notes:
Explain why static word guessing breaks under daily traffic swings. Below `b_spec_off`, extra guessed words use idle math units while waiting on memory wires. At or above `b_spec_off`, math units are already full, so checking rejected guesses delays every active user.
-->

---

# Family 2 · `BitSmith` (Quantization)

- **Contract:** `rooflineos.precision.v1`
- **Problem & why it is hard:** Moving 16-bit weights saturates memory wires, but rare 50x signal spikes ruin naive 4-bit rounding by stretching the scale and crushing normal weights to zero.
- **Physical change:** Shift spike scales onto weights (SmoothQuant), protect the salient 1% of channels (AWQ W4A16), keep spikes in a tiny rank-16 FP16 branch (SVDQuant W4A4), scale every 16 values separately (NVFP4 microscaling), and compare `2:4` structured zero patterns against CSR.
- **Limit:** `information` & `waiting_or_movement`.
- **Disproof test:** Compile a full-precision FP16/BF16 checkpoint (never pre-quantized GGUF) on a named chip; reject if held-out task scores drop outside tolerance or step bytes/latency fail to shrink.

<!--
Speaker Notes:
State the BitSmith evidence boundary clearly. The local profiler measures synthetic tensor MSE only (`task_quality_evaluated: false`, `claims_allowed: false`). Real approval requires compiling a full-precision checkpoint on target silicon and checking held-out task scores.
-->

---

# Family 3 · `TinyForge` (Edge/MCU)

- **Contract:** `rooflineos.edge.v1`
- **Target envelope:** `ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash)` (`256 KB` SRAM / `1 MB` Flash) and `NVIDIA Jetson Thor (128 GB)`.
- **Problem & why it is hard:** Early image layers create pixel maps larger than `256 KB` working RAM, and bare-metal chips have no swap disk so crossing `256 KB` causes an instant crash.
- **Physical change:** Run early layers on small `4x4` spatial tiles at a time (MCUNetV2 patching), overwrite channel buffers in place with ahead-of-time code (TinyEngine AOT), and extract board-sized sub-networks from one parent network (OFA).
- **Limit:** `boundary_constraint` (hard SRAM crash wall).
- **Disproof test:** Run full-frame vs `4x4` patch binaries on a named MCU board or cycle-accurate emulator; fail if peak SRAM exceeds `256 KB` or loop deadlines slip.

<!--
Speaker Notes:
Contrast GPU slowdowns with microcontroller hard walls. On a 256 KB Cortex-M7, crossing peak working RAM does not slow execution down; the chip crashes immediately. Tile-by-tile scheduling trades tiny border recomputation to keep peak working bytes inside 256 KB SRAM.
-->

---

# Family 4 · `ClusterCoPilot` (Cluster)

- **Contract:** `rooflineos.training.v1`
- **Problem & why it is hard:** Unsharded optimizer states (`16 * params_b` GB) overflow single-GPU memory, while cross-server cables (`50` GB/s) are 18x–36x slower than intra-node NVLink (`900.0`–`1800.0` GB/s).
- **Physical change:** Keep frequent per-layer splits inside one server's NVLink (Tensor Parallelism), push coarser stage handoffs and sharded optimizer states across inter-node links (Pipeline Parallelism + ZeRO-3/FSDP + Ring All-Reduce), and use 4-bit base weights plus rank-16 BF16 adapters (QLoRA) for single-GPU tuning.
- **Limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Run bounded baseline vs candidate multi-node training jobs on a pinned dataset split; reject if step time, network wait, convergence, or checkpoint recovery regresses.

<!--
Speaker Notes:
Highlight the physical cable speed ratio directly. Sending per-layer tensor all-reduces over 50 GB/s inter-node cables leaves every GPU waiting on network packets. Keeping tensor splits inside NVLink and sharding optimizer states fits per-GPU HBM without cross-node stalls.
-->

---

# Family 5 · `FastGen` (Visual)

- **Contract:** `rooflineos.visual.v1`
- **Problem & why it is hard:** High-resolution images and video create tens of thousands of tokens, so all-to-all `N^2` attention overflows `rtx_5090_32gb` (`32 GB`) memory and memory wire bandwidth.
- **Physical change:** Compress frames `32x`/`64x` instead of `8x` (DC-AE, cutting tokens `16x` and `N^2` pairs `256x`), swap Softmax for linear `O(N*d)` attention (SANA) or sparse `O(N log N)` video attention (Radial Attention), predict across 10 resolution scales (VAR/HART), and pack weights into 4 bits with a 16-bit spike branch (SVDQuant W4A4).
- **Limit:** `waiting_or_movement`.
- **Disproof test:** Run matched baseline vs candidate pipelines on a pinned prompt/clip set on a named GPU with blind human visual scoring; reject if motion stability or blind ratings drop outside tolerance.

<!--
Speaker Notes:
Stress that visual speedups without blind human visual checks are invalid. FastGen's acceptance contract requires a pinned clip set, a blind perceptual rubric, and logged reviewer disagreement before any quality claim is allowed.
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
Explain how the two repositories close the loop safely. Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends observed drift proposals back to Atlas via `?drift_b64=`. Neither side can auto-promote claims.
-->

---

# What This Deck Does Not Show (`claims_allowed: false`)

This deck presents **analytical chip physics models and governance contracts**—not measured production hardware benchmarks.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live GPU, MCU serial board, visual runtime, or multi-node cluster is attached in the local sandbox.
2. **`HOLD` Gate 2 — Production Auth & Signing:** No production IdP/JWKS issuer, governed asymmetric report signing keys, or HTTPS CSRF secret is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind visual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing engineering discipline. RooflineOS makes memory wire limits, capacity walls, and rollback gates explicit, while refusing to claim live hardware speedups until external silicon, production credentials, and independent human reviewers close all three HOLD gates.
-->
