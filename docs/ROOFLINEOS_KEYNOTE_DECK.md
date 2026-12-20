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
- **Core Idea:** Measure every AI workload against real chip wires, hard storage walls, and automatic undo gates.

<!--
Speaker Notes:
Start by stating the honesty boundary clearly. This deck presents deterministic chip-physics math models, five hardware family planners, and fail-closed safety checklists. No fabricated chip speed numbers are shown, and `claims_allowed: false` stays locked until external hardware and independent human review gates clear.
-->

---

# The Memory Wall: Real Wires vs. Real Calculators

- An AI program stores billions of fixed numbers (weights) and multiplies them with your text or image to pick the next word or pixel.
- Inside an AI chip, a **large storage area** holds those billions of numbers, a **fast calculator** multiplies them, and **wires** connect the two.
- To write just **one** new word, the chip carries all those billions of numbers over the wires to the calculator, multiplies them once, and picks one word — then carries them all over again for the next word.
- On `h100_sxm_80gb`, the calculator multiplies numbers **295.22** times faster than the wires carry each byte (`989.0` TFLOP/s vs `3.35` TB/s). Writing one word at a time uses only **0.34%** of calculator speed and leaves it empty **99.66%** of the time.
- **What flips the limit:** Grouping many users or checking several guessed words in one pass reuses the carried numbers, pushing math per byte past the balance point (**ridge point**).

<!--
Speaker Notes:
Explain the physical chip from zero background with zero metaphors. Model numbers sit in the chip's large storage area (HBM), while multiplication happens in the fast calculator (tensor cores). Writing one word at a time forces the chip to carry billions of numbers over the wires for tiny math, leaving the calculator empty 99.66% of the time on H100 until batching crosses the balance point.
-->

---

# 2.5D Roofline Diagram Spec & Pinned Catalog

```text
  Achieved Speed (Trillions of Math Ops / Second, log)
    ^
    |  B200 Roof (2250.0 TF)         ______________________  <- Calculator-Bound
    |                           /  Balance = 281.25 ops/byte
    |  H100 Roof (989.0 TF)      /   ______________________
    |                       /   /  Balance = 295.22 ops/byte
    |  Wire-Speed-Bound    /   /
    |  Slope = Wire BW    /   /   [1-User Word Write sits left of balance]
    |  (3.35 - 8.0 TB/s) /   /    [Prompt Read & Many-User sit right]
    +--------------------------------------------------------------->
                          Math Operations per Byte Carried (FLOPs / Byte, log)
```

- **Catalog targets:** `h100_sxm_80gb`, `b200_192gb`, `rtx_5090_32gb`, `apple_m4_max_128gb`, `jetson_thor_128gb`, `cortex_m7_256kb`.
- **2.5D depth layer:** Tracks hard chip storage size (`GB` or `KB`) and chip-to-chip cable speed (`GB/s`) to show when storage size or cables cap speed before calculators do.

<!--
Speaker Notes:
Walk through the 2.5D roofline diagram spec in plain words. The horizontal axis is math operations done per byte carried over wires, the vertical axis is achieved calculator speed, and the depth layer tracks hard storage walls (such as 80 GB on H100 or 256 KB on Cortex-M7) and cross-chip cable speed. Every number comes straight from `platform/backend/app/config.py`.
-->

---

# Family 1 · `ElasticServe` (Serving)

- **Contract:** `rooflineos.serving.v1`
- **Problem & why it is hard:** Each chat saves short-term notes of earlier words. Reserving one giant fixed space per user wastes storage, long documents freeze live replies, and busy traffic fills calculators that sit empty in quiet hours.
- **Physical change:** Break saved chat notes into small 16-word pieces so unused space is shared (block-paged KV), trim old words for readers that only look nearby (DuoAttention), split document reading and word writing onto separate chips (PD disaggregation), and turn extra word guessing off once users reach the cutoff (`b_spec_off=24` H100 / `28` B200, hysteresis-gated speculative decoding).
- **Limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Compare always-on guessing vs cutoff-gated guessing below and above `b_spec_off` on a pinned live-traffic trace.

<!--
Speaker Notes:
Explain why static word guessing breaks under daily traffic swings. Below `b_spec_off`, checking extra guessed words uses empty calculator time while waiting on memory wires. At or above `b_spec_off`, calculators are already full, so checking rejected guesses delays every active user.
-->

---

# Family 2 · `BitSmith` (Quantization)

- **Contract:** `rooflineos.precision.v1`
- **Problem & why it is hard:** Storing each number with 4 binary digits instead of 16 cuts bytes carried over wires by 4x, but rare 50x spikes in flowing numbers stretch one shared 4-bit range and crush normal numbers to zero.
- **Physical change:** Divide flowing spikes down and scale stored numbers up before rounding (SmoothQuant), protect the most important 1% of stored columns (AWQ W4A16), pull rare huge numbers into a tiny separate 16-bit list (SVDQuant W4A4), scale every 16 numbers separately (NVFP4 microscaling), and compare 2-out-of-4 zero patterns (`2:4`) against general zero-skipping tables (CSR).
- **Limit:** `information` & `waiting_or_movement`.
- **Disproof test:** Shrink a full-precision 16-bit model file (never pre-shrunk GGUF) on a named chip; reject if held-out task scores drop outside tolerance or bytes moved and per-word delay fail to shrink.

<!--
Speaker Notes:
State the BitSmith evidence boundary clearly. The local profiler measures synthetic rounding error only (`task_quality_evaluated: false`, `claims_allowed: false`). Real approval requires shrinking a full-precision 16-bit model on target silicon and checking held-out task scores.
-->

---

# Family 3 · `TinyForge` (Edge/MCU)

- **Contract:** `rooflineos.edge.v1`
- **Target envelope:** `ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash)` (`256 KB` working memory / `1 MB` permanent storage) and `NVIDIA Jetson Thor (128 GB)`.
- **Problem & why it is hard:** Early photo-processing steps create temporary pixel grids larger than `256 KB` of working memory, and bare sensor chips have no backup disk so crossing `256 KB` causes an instant crash.
- **Physical change:** Process early photo steps in small `4x4` pixel squares instead of all at once (MCUNetV2 patching), overwrite finished color channels in place with pre-built instructions (TinyEngine AOT), and extract board-sized sub-networks from one parent network (OFA).
- **Limit:** `boundary_constraint` (hard working-memory crash wall).
- **Disproof test:** Run full-photo vs `4x4` square-scheduled binaries on a named sensor board or cycle-accurate simulator; fail if peak working memory exceeds `256 KB` or control-loop deadlines slip.

<!--
Speaker Notes:
Contrast big AI chip slowdowns with sensor chip hard walls. On a 256 KB Cortex-M7, crossing peak working memory does not slow the chip down; it crashes immediately. Processing small 4x4 pixel squares trades tiny border rework to keep temporary numbers inside 256 KB.
-->

---

# Family 4 · `ClusterCoPilot` (Cluster)

- **Contract:** `rooflineos.training.v1`
- **Problem & why it is hard:** Training stores model numbers, error signals, and update history (`16 * params_b` GB), overflowing one chip's storage. Network cables between server boxes (`50` GB/s) are 18x–36x slower than fast wires inside one server (`900.0`–`1800.0` GB/s).
- **Physical change:** Keep frequent per-layer sum-and-share traffic inside one server's fast wires (Tensor Parallelism), push coarser stage handoffs and split-up training history across cross-server cables (Pipeline Parallelism + ZeRO-3/FSDP + Ring All-Reduce), and freeze 4-bit base numbers with tiny 16-bit add-on tables (QLoRA) for single-chip adaptation.
- **Limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Run bounded baseline vs candidate multi-server training jobs on a pinned dataset split; reject if step time, cable wait, learning error drop, or checkpoint recovery regresses.

<!--
Speaker Notes:
Highlight the physical cable speed ratio directly. Sending per-layer sum-and-share traffic over 50 GB/s cross-server cables leaves every calculator empty waiting on network packets. Keeping per-layer splits inside fast in-server wires and splitting training history fits per-chip storage without cross-server stalls.
-->

---

# Family 5 · `FastGen` (Visual)

- **Contract:** `rooflineos.visual.v1`
- **Problem & why it is hard:** Sharp images and video split into tens of thousands of visual pieces, so comparing every piece to every other piece (`N^2`) overflows `rtx_5090_32gb` (`32 GB`) storage and wire speed.
- **Physical change:** Pack image grids `32x`/`64x` smaller instead of `8x` (DC-AE, cutting pieces `16x` and `N^2` pairs `256x`), swap all-pairs weighting for linear `O(N*d)` passes (SANA) or sparse distance-fading `O(N log N)` video passes (Radial Attention), build images across 10 size steps (VAR/HART), and pack weights into 4 bits with a tiny 16-bit spike list (SVDQuant W4A4).
- **Limit:** `waiting_or_movement`.
- **Disproof test:** Run matched baseline vs candidate visual pipelines on a pinned prompt/clip set on a named chip with blind human visual grading; reject if motion stability or blind ratings drop outside tolerance.

<!--
Speaker Notes:
Stress that visual speedups without blind human visual checks are invalid. FastGen's acceptance contract requires a pinned clip set, a blind visual grading rubric, and logged reviewer disagreement before any quality claim is allowed.
-->

---

# Fail-Closed Preflight, Canary Rollback & Cross-Plane Wire

- **Preflight Gate (`production_preflight.py`):** 5 shared safety controls (real login server, cryptographic signing, encrypted anti-forgery sessions, independent human reviewer, logged undo rule) + 2 family controls (7 checks). Any missing control outputs `BLOCKED_FOR_PRODUCTION_ACCEPTANCE` with `claims_allowed: false`.
- **Governed Canary (`router_fleet.py`):** Save current settings -> apply candidate cutoffs -> check `/admin/status` + `/metrics` reply time -> automatic restore on any breach.
- **Cross-Plane Contracts:**
  - Atlas -> RooflineOS: `/?handoff_b64=<MissionSpec>` (SHA-256 source pinned)
  - RooflineOS -> Atlas: `/blind?drift_b64=<DriftProposal>` (blind curator review)

<!--
Speaker Notes:
Explain how the two repositories close the loop safely. Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends observed drift proposals back to Atlas via `?drift_b64=`. Neither side can auto-promote claims.
-->

---

# What This Deck Does Not Show (`claims_allowed: false`)

This deck presents **deterministic chip-physics math models and safety-gate contracts**—not measured live hardware speed reports.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live AI chip, sensor serial board, visual runtime, or multi-server cluster is attached in this local sandbox.
2. **`HOLD` Gate 2 — Production Login & Signing:** No production login server (IdP/JWKS), governed cryptographic signing keys, or encrypted anti-forgery secret (HTTPS CSRF) is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind visual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing engineering discipline. RooflineOS makes memory wire limits, storage walls, and automatic undo gates explicit, while refusing to claim live hardware speedups until external silicon, production credentials, and independent human reviewers close all three HOLD gates.
-->
