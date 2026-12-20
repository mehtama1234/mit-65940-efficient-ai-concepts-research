#!/usr/bin/env python3
"""Deterministic generator and verifier for RooflineOS hardware-track conference briefs.

Generates:
  - docs/ROOFLINEOS_CONFERENCE_WHITEPAPER.md
  - docs/ROOFLINEOS_KEYNOTE_DECK.md

Honesty & Plain-Language invariants:
  - Pins real hardware catalog entries directly from platform/backend/app/config.py.
  - Never fabricates GPU benchmark numbers or flips `claims_allowed` to `true`.
  - Enforces 0 analogies, 0 banned marketing cliches, 0 vague circular words,
    and explicit "What This Document Does Not Show" boundaries.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "platform" / "backend"
DOCS_DIR = REPO_ROOT / "docs"
WHITEPAPER_PATH = DOCS_DIR / "ROOFLINEOS_CONFERENCE_WHITEPAPER.md"
DECK_PATH = DOCS_DIR / "ROOFLINEOS_KEYNOTE_DECK.md"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import HARDWARE_CATALOG  # noqa: E402
from app.physics.roofline import compute_roofline  # noqa: E402

BANNED_CLICHES: tuple[str, ...] = (
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "synergy",
)

BANNED_ANALOGIES: tuple[str, ...] = (
    "chef",
    "kitchen",
    "pantry",
    "restaurant",
    "vases",
    "workbench",
    "index cards",
    "imagine a ",
    "like a ",
)

BANNED_VAGUE_WORDS: tuple[str, ...] = (
    "works better",
    "more robust",
    "more efficient",
    "better performance",
    "higher accuracy",
    "more scalable",
)

HARDWARE_FAMILIES: tuple[tuple[str, str, str], ...] = (
    ("ElasticServe", "Serving", "rooflineos.serving.v1"),
    ("BitSmith", "Quantization", "rooflineos.precision.v1"),
    ("TinyForge", "Edge/MCU", "rooflineos.edge.v1"),
    ("ClusterCoPilot", "Cluster", "rooflineos.training.v1"),
    ("FastGen", "Visual", "rooflineos.visual.v1"),
)

PINNED_SOURCES: tuple[str, ...] = (
    "platform/backend/app/config.py",
    "platform/backend/app/physics/roofline.py",
    "platform/backend/app/physics/serving.py",
    "platform/backend/app/physics/compression.py",
    "platform/backend/app/physics/edge.py",
    "platform/backend/app/physics/cluster.py",
    "platform/backend/app/physics/visual.py",
    "platform/backend/app/services/production_preflight.py",
    "platform/backend/app/services/router_fleet.py",
    "platform/backend/app/services/frontier_bridge.py",
)


def _sha256_file(rel_path: str) -> str:
    full = REPO_ROOT / rel_path
    return hashlib.sha256(full.read_bytes()).hexdigest()


def _hardware_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for hw_id, hw in HARDWARE_CATALOG.items():
        rf_b1 = compute_roofline(hardware_id=hw_id, batch_tokens=1, hidden_dim=4096, bytes_per_elem=2)
        rows.append(
            {
                "id": hw["id"],
                "name": hw["name"],
                "peak_fp16_tflops": hw["peak_fp16_tflops"],
                "hbm_bw_tb_s": hw["hbm_bw_tb_s"],
                "hbm_gb": hw["hbm_gb"],
                "nvlink_gbps": hw["nvlink_gbps"],
                "b_spec_off": hw["b_spec_off"],
                "hourly_usd": hw["hourly_usd"],
                "ridge_flops_per_byte": rf_b1["ridge_point_flops_per_byte"],
                "b1_util_pct": rf_b1["utilization_pct"],
            }
        )
    return rows


def _format_hardware_table(rows: list[dict[str, Any]]) -> str:
    lines = [
        "| Hardware ID | Target Name | Peak FP16 (TFLOP/s) | Memory BW (TB/s) | Ridge Point (FLOP/B) | Memory (GB) | NVLink (GB/s) | `b_spec_off` | B=1 Util (%) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['id']}` | {r['name']} | {r['peak_fp16_tflops']} | {r['hbm_bw_tb_s']} "
            f"| {r['ridge_flops_per_byte']} | {r['hbm_gb']} | {r['nvlink_gbps']} "
            f"| {r['b_spec_off']} | {r['b1_util_pct']}% |"
        )
    return "\n".join(lines)


def _format_source_pin_table() -> str:
    lines = [
        "| Source Path | Inspection Scope | SHA-256 |",
        "|---|---|---|",
    ]
    for rel in PINNED_SOURCES:
        lines.append(f"| `{rel}` | `complete_source_read` | `{_sha256_file(rel)}` |")
    return "\n".join(lines)


def build_whitepaper() -> str:
    rows = _hardware_rows()
    hw_table = _format_hardware_table(rows)
    pin_table = _format_source_pin_table()
    h100 = next(r for r in rows if r["id"] == "h100_sxm_80gb")
    b200 = next(r for r in rows if r["id"] == "b200_192gb")
    rtx5090 = next(r for r in rows if r["id"] == "rtx_5090_32gb")
    thor = next(r for r in rows if r["id"] == "jetson_thor_128gb")
    m7 = next(r for r in rows if r["id"] == "cortex_m7_256kb")
    h100_idle_pct = round(100.0 - float(h100["b1_util_pct"]), 2)

    return f"""# RooflineOS Hardware-Track Conference Whitepaper

**Document Status:** `review_status: "draft_awaiting_meaning_review"` · `claims_allowed: false` · `execution_authorized: false`
**Track:** Hardware-Systems & Efficient AI Co-Design (MIT 6.5940 First-Principles Reference)
**Governance Boundary:** Deterministic physics models and control-plane contracts only. Zero measured live GPU, microcontroller, or cluster acceptance claims.

---

## 1. Plain-Language First Principles: The Memory Wall & Roofline Physics

### The Core Hardware Problem
Why does a fast AI chip sit almost completely idle when writing an answer for one user, one word at a time?

### What Actually Happens Inside the Chip
A GPU chip can multiply numbers much faster than it can carry those numbers from main memory to its math units.

- The model's stored numbers (weights) sit in large off-chip memory (HBM).
- The math units (tensor cores) sit inside the compute chip, next to tiny fast on-chip memory (SRAM).
- Wires between main memory and the math units can carry only a fixed number of bytes per second (memory bandwidth).
- When the model writes one word at a time, the chip must read billions of stored numbers from main memory just to do a tiny amount of math on one word.
- Because carrying bytes across those wires is slow compared to doing math, the math units on `{h100['id']}` use only **{h100['b1_util_pct']}%** of their peak speed and sit idle **{h100_idle_pct}%** of the time waiting for bytes to arrive.

### What Changes the Bottleneck
If the chip processes many users together, or checks several guessed words at once, it reads the stored model numbers from main memory only once and reuses them for many math operations. Once the math done per byte crosses the chip's balance point (**ridge point**), the speed limit flips from wire speed (memory bandwidth) to math speed (compute throughput).

### What Simple Single-Chip Math Leaves Out
Real chips have multiple on-chip cache layers, instruction scheduling limits, and different math speeds for different number formats. Single-chip wire speed also does not capture slow cables between separate GPUs or heat limits on small edge boards.

### Pinned Hardware Catalog (`platform/backend/app/config.py`)
All numbers below come directly from `HARDWARE_CATALOG` and deterministic calculations from `compute_roofline(batch_tokens=1, hidden_dim=4096, bytes_per_elem=2)`. They are catalog specs and analytical models, not measured silicon benchmarks:

{hw_table}

What these catalog numbers show directly:
- On `{h100['id']}`, writing one word in 16-bit format (FP16) uses only **{h100['b1_util_pct']}%** of peak math speed because the chip needs **{h100['ridge_flops_per_byte']} math operations per byte** to keep its math units full.
- On `{b200['id']}`, both peak math speed (`{b200['peak_fp16_tflops']}` TFLOP/s) and main memory wire speed (`{b200['hbm_bw_tb_s']}` TB/s) increase together, placing its balance point at **{b200['ridge_flops_per_byte']} math operations per byte**.
- On `{thor['id']}`, memory wire speed (`{thor['hbm_bw_tb_s']}` TB/s) is much smaller relative to peak math speed (`{thor['peak_fp16_tflops']}` TFLOP/s), pushing its balance point up to **{thor['ridge_flops_per_byte']} math operations per byte**.
- On `{m7['id']}`, total chip memory capacity (`256 KB` working RAM / `1 MB` flash storage) is the hard wall long before math speed matters.

---

## 2. Deep 5-Whys Across All 5 Hardware Families

Every RooflineOS hardware family traces its design down to one of six fundamental physical or system limits: `information`, `waiting_or_movement`, `feedback_or_delay`, `sample_support`, `boundary_constraint`, or `incentive_or_proxy_gap`.

### 2.1 Serving — `ElasticServe` (`rooflineos.serving.v1`)
1. **Why this is a problem:** Serving live users wastes chip memory and adds long pauses. Reserving one giant continuous block of memory for each user's maximum possible conversation length leaves large chunks of memory unused. Mixing long prompt reads with single-word writes freezes active users while a long prompt finishes.
2. **Why it is hard:** Traffic changes minute by minute. When only a few users are active, the chip's math units sit idle waiting for bytes from memory. When many users arrive at once, the math units fill up completely. A static serving rule that speeds up low traffic will overload the math units during busy traffic.
3. **What physically changes and why it works:**
   - Split each user's stored conversation memory into fixed 16-token blocks (block-paged KV memory, `block_size=16`) so free memory blocks are shared across users instead of sitting empty in reserved slabs.
   - Keep full conversation history only for the few attention heads that actually look far back, while trimming older tokens for local heads (DuoAttention retrieval/streaming head splitting), cutting the bytes read on every step.
   - Run heavy prompt reading and single-word writing on separate chip pools (Prefill/Decode disaggregation) so a long prompt never blocks active word generation.
   - Guess extra words ahead of time only while active batch size is below the chip's cutoff (`b_spec_off={h100['b_spec_off']}` on H100 and `{b200['b_spec_off']}` on B200), and turn guessing off with a deadband (`0 <= b_on < b_off`, hysteresis-gated speculative decoding) once the math units are full so rejected guesses never slow down real users.
4. **Which fundamental limit it hits (`waiting_or_movement` and `feedback_or_delay`):** Low-user serving stalls waiting for bytes to cross memory wires, while high-user guessing queues behind full math units and raises step delay.
5. **What test proves it wrong:** On a named GPU with a pinned production traffic trace, compare always-on word guessing against cutoff-gated guessing below `b_spec_off` and at or above `b_spec_off`. If always-on guessing beats cutoff-gated guessing at or above `b_spec_off` without breaking latency targets, the cutoff boundary is wrong.

### 2.2 Quantization — `BitSmith` (`rooflineos.precision.v1`)
1. **Why this is a problem:** Reading 16-bit model weights from main memory for every generated word saturates memory wires. Cutting weights from 16 bits down to 4 bits cuts the bytes moved per word by 4x, which directly cuts wire wait time.
2. **Why it is hard:** A tiny fraction of signal channels (activations) carry spikes 50x larger than normal values. If you force all numbers in a layer onto one shared 4-bit scale, those rare spikes stretch the scale so wide that normal model weights round to zero and destroy output quality.
3. **What physically changes and why it works:**
   - Shift part of the large signal scale from activations onto weights before rounding (`s_j = |x_j|^alpha / |w_j|^(1-alpha)`, SmoothQuant), shrinking the worst spikes before 4-bit or 8-bit conversion.
   - Protect the most important 1% of weight channels by scaling them up before 4-bit rounding (AWQ W4A16) so key channels keep fine step sizes while 99% of weights shrink to 4 bits.
   - Pull the largest spikes into a tiny side branch kept in 16-bit math (rank-16 FP16 branch, SVDQuant W4A4) so the main 4-bit weights and 4-bit signals stay narrow and accurate.
   - Give every tiny group of 16 numbers its own 8-bit scale factor (NVFP4 microscaling) so one spike only affects 16 neighbors instead of thousands, and compare hardware-friendly 2-out-of-4 zero patterns (`2:4` structured sparsity) against general sparse tables (CSR) that add index lookup overhead.
4. **Which fundamental limit it hits (`information` and `waiting_or_movement`):** Using fewer bits per weight moves fewer bytes across memory wires, but rounding throws away real signal whenever rare spikes dominate the number grid.
5. **What test proves it wrong:** Compile a full-precision (FP16/BF16, never pre-quantized GGUF) checkpoint with a pinned calibration dataset on a named chip. If outlier-protected 4-bit weights drop held-out task scores outside the preset tolerance, or fail to cut bytes moved and step latency compared to FP16, reject the format.

### 2.3 Edge/MCU — `TinyForge` (`rooflineos.edge.v1`)
1. **Why this is a problem:** Small microcontrollers in sensors and robots have almost no working memory. For example, `{m7['id']}` has only `256 KB` of working RAM (SRAM) and `1 MB` of flash storage. Even when a small neural network's weights fit inside `1 MB` of flash, its first few image layers create intermediate pixel maps that exceed `256 KB` of working RAM.
2. **Why it is hard:** A bare-metal microcontroller has no virtual memory and no swap disk. If peak working memory crosses `256 KB` by even one byte, the program crashes immediately instead of slowing down.
3. **What physically changes and why it works:**
   - Process the first few heavy image layers on small `4x4` spatial tiles at a time instead of the whole image at once (MCUNetV2 patch-based scheduling), shrinking the largest temporary pixel buffer to fit inside `256 KB` RAM.
   - Generate fixed machine code ahead of time that overwrites old channel buffers in place during depthwise convolutions (TinyEngine AOT in-place codegen), removing extra temporary copies.
   - Search one shared parent network to extract sub-networks sized to each board's exact RAM, flash, and latency budget (Once-for-All supernet search) across devices from `{m7['id']}` up to `{thor['id']}`.
4. **Which fundamental limit it hits (`boundary_constraint`):** Hard physical SRAM capacity is a strict wall; crossing `256 KB` causes an immediate out-of-memory failure on bare-metal silicon.
5. **What test proves it wrong:** Run full-frame versus `4x4` patch-scheduled compiled binaries on a named microcontroller board (or explicit cycle-accurate emulator) with a pinned sensor workload. If peak working RAM exceeds `256 KB` or frame time jitter breaks the control-loop deadline, the build fails.

### 2.4 Cluster — `ClusterCoPilot` (`rooflineos.training.v1`)
1. **Why this is a problem:** Large models do not fit on one GPU during training. Storing unsharded weights, gradients, and optimizer states takes roughly `16 * params_b` GB of memory, overflowing `80 GB` or `192 GB` of chip memory. Splitting training across multiple servers adds heavy network transfers between GPUs.
2. **Why it is hard:** Wires inside one server node (NVLink: `{h100['nvlink_gbps']}` GB/s on H100, `{b200['nvlink_gbps']}` GB/s on B200) carry 18x to 36x more bytes per second than cables between separate server nodes (`50` GB/s). If a training split sends frequent per-layer synchronization over `50` GB/s inter-node cables, every GPU stalls waiting for network packets.
3. **What physically changes and why it works:**
   - Keep layer-splitting communication strictly inside one server's fast NVLink wires (intra-node Tensor Parallelism) so frequent all-reduce sums never touch slow cross-server cables.
   - Place coarser stage-to-stage handoffs and split optimizer storage across the slower `50` GB/s cross-server links (Pipeline Parallelism and ZeRO-3/FSDP), and pass gradient chunks in a ring (Ring All-Reduce) so every link stays busy without one central bottleneck.
   - For single-GPU fine-tuning, freeze base weights in 4-bit storage and train only small 16-bit adapter matrices (QLoRA: 4-bit NF4 base + rank-16 BF16 adapters), keeping total memory inside one chip's HBM.
4. **Which fundamental limit it hits (`waiting_or_movement` and `boundary_constraint`):** Unsharded optimizer states exceed per-GPU HBM capacity, and sending frequent sync traffic over slow inter-node cables leaves math units idle waiting for network bytes.
5. **What test proves it wrong:** Run bounded baseline and candidate training jobs on a named multi-node cluster with a pinned dataset split. If step time, communication wait fraction, loss convergence, or checkpoint-restart recovery regresses, reject the placement plan.

### 2.5 Visual — `FastGen` (`rooflineos.visual.v1`)
1. **Why this is a problem:** Generating high-resolution images and multi-second video creates tens of thousands of visual tokens. Standard attention compares every token against every other token, so memory and math grow with the square of token count (`N^2`), overflowing consumer GPU memory such as `{rtx5090['id']}` (`32 GB`).
2. **Why it is hard:** Simply shrinking the image or dropping frames blurs fine edges and causes objects to flicker across video frames. Cutting attention work must preserve spatial detail and frame-to-frame motion.
3. **What physically changes and why it works:**
   - Compress image grids by `32x` or `64x` instead of `8x` before running the generator (DC-AE deep-compression autoencoder). Moving from `8x` to `32x` cuts token count per frame by `16x` and cuts quadratic token pairs by `256x`.
   - Replace all-to-all Softmax attention with linear-time ReLU attention `O(N*d)` (SANA) for images, or sparse distance-decaying attention `O(N log N)` (Radial Attention) for long video, removing `N^2` memory blowup.
   - Generate images from coarse grids to fine grids across 10 resolution steps (VAR/HART next-scale prediction) and pack generator weights into 4 bits with a tiny 16-bit spike branch (SVDQuant W4A4) so the whole pipeline fits inside `32 GB` of GPU memory.
4. **Which fundamental limit it hits (`waiting_or_movement`):** Quadratic attention matrices force the chip to write and read gigabytes of temporary scores across memory wires on every denoising step.
5. **What test proves it wrong:** Run matched baseline and candidate visual pipelines on a pinned prompt and video-clip set on a named GPU, followed by blind human visual scoring. If motion stability or blind human ratings drop outside tolerance, the speedup is rejected.

---

## 3. Fail-Closed Preflight Gate & Governed Canary Rollback

RooflineOS separates **analytical planning** from **live production changes** using two fail-closed backend engines:

1. **Production Acceptance Preflight (`platform/backend/app/services/production_preflight.py`):**
   - Checks **5 shared governance controls** (production identity provider/JWKS with local test fixtures off, asymmetric report signing keys, HTTPS origin-bound session plus a `>=32`-char CSRF secret, an independent human reviewer separate from the operator, and an auditable rollback/kill rule) plus **2 family-specific controls** (7 checks per family).
   - Any missing control returns `overall_status: "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"` with a deterministic SHA-256 `receipt_sha256`.
   - Hardcoded honesty rule: `claims_allowed: false` and `execution_authorized: false`.
2. **Governed Canary Rollout & Auto-Rollback (`platform/backend/app/services/router_fleet.py`):**
   - Step 1 (**Snapshot**): Reads `/admin/status` and Prometheus `/metrics` from an allowlisted origin (`ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS`). Aborts before making any change (`aborted_before_apply`) if the router is unreachable.
   - Step 2 (**Apply**): Posts the candidate serving policy (`0 <= b_on < b_off`, `prefix_chars`).
   - Step 3 (**Canary Probe**): Re-reads `/admin/status` and `/metrics` to verify exact threshold match and check `roofline_request_latency_ms_sum / count <= kill_max_avg_latency_ms`.
   - Step 4 (**Auto-Rollback**): On any probe error, threshold mismatch, or latency breach, immediately reapplies `rollback_snapshot` and logs `outcome: "auto_rolled_back"` with a SHA-256 receipt and `claims_allowed: false`.

---

## 4. Cross-Plane Wire Architecture (`?handoff_b64=` & `?drift_b64=`)

RooflineOS operates as the **Hardware Execution & Physics Plane** paired with **Frontier Signal Atlas** (the Research & Triangulation Plane) over two stateless, auditable URL contracts:

```text
  [Frontier Signal Atlas]  ──  /?handoff_b64=<base64url(MissionSpec)>  ──>  [RooflineOS Floor]
   (/floor or /studio)         • SHA-256 pinned source trend                 • Decodes in MissionHandoffBanner
                               • Fundamental limit + disproof test           • Compiles bounded family plan
                               • claims_allowed: false                       • Runs fail-closed preflight gate

  [RooflineOS Audit/Canary] ── /blind?drift_b64=<base64url(DriftProposal)> ─> [Frontier Signal Atlas]
   (auditHelpers.ts)           • Receipt SHA-256 + observed breach           • Queued for blind curator review
                               • Never auto-promotes claims                  • claims_allowed: false
```

- **Inbound (`?handoff_b64=`):** Carries a UTF-8 Base64URL JSON `MissionSpec` pinned to a validated trend's `source_sha256`. RooflineOS maps the trend via `frontier_bridge.py` to one of the 5 hardware families without authorizing live execution.
- **Outbound (`?drift_b64=`):** Sent by `auditHelpers.ts` when a receipt or canary probe exposes a gap between a published trend claim and hardware physics. `claims_allowed` stays fixed at `false` in both directions.

---

## 5. What This Whitepaper Does Not Show (`claims_allowed: false`)

This document is an **implementation and physics-contract brief**, not a production benchmark report. It **does not show**:

- Measured throughput, latency, energy, or perplexity on live NVIDIA H100, B200, RTX 5090, Jetson Thor, Apple M4 Max, or ARM Cortex-M7 hardware.
- Quantized model compilation, real held-out task scores on full-precision checkpoints, or blind human visual ratings.
- Authenticated production deployment, customer fleet telemetry, or human Meaning Review sign-off.

### Three External `HOLD` Gates (0/5 Families Cleared)

| External Gate | Status | What Remains Blocked |
|---|---|---|
| **Gate 1 — Named Target Hardware & Real Workloads** | `HOLD` | No live GPU (`/dev/nvidia0`), edge serial board (`/dev/ttyUSB*`/`/dev/ttyACM*`), visual runtime, or multi-node cluster is attached in this sandbox. All physics solvers run deterministic analytical or synthetic-tensor models only. |
| **Gate 2 — Production Identity, Signing & Governance** | `HOLD` | No external production IdP/JWKS issuer, governed asymmetric report signing keys, or HTTPS origin-bound CSRF secret is provisioned. Local fixture identities cannot clear production preflight. |
| **Gate 3 — Independent Human Meaning Review & Blind Evaluation** | `HOLD` | No independent human reviewer (distinct from operator) has completed Meaning Review, blind visual review, or robotics safety sign-off. Until all three gates clear, `claims_allowed: false` and `execution_authorized: false` remain enforced. |

---

## 6. Pinned Source Provenance

{pin_table}
"""


def build_keynote_deck() -> str:
    rows = _hardware_rows()
    h100 = next(r for r in rows if r["id"] == "h100_sxm_80gb")
    b200 = next(r for r in rows if r["id"] == "b200_192gb")
    rtx5090 = next(r for r in rows if r["id"] == "rtx_5090_32gb")
    m4 = next(r for r in rows if r["id"] == "apple_m4_max_128gb")
    thor = next(r for r in rows if r["id"] == "jetson_thor_128gb")
    m7 = next(r for r in rows if r["id"] == "cortex_m7_256kb")
    h100_idle_pct = round(100.0 - float(h100["b1_util_pct"]), 2)

    slides: list[str] = [
        # Slide 1
        f"""# RooflineOS: Hardware-Track Keynote
### First-Principles Chip Physics & Fail-Closed Control for Efficient AI

- **Status:** `review_status: "draft_awaiting_meaning_review"`
- **Governance:** `claims_allowed: false` · `execution_authorized: false`
- **Core Idea:** Measure every AI workload against real memory wires, hard memory capacity walls, and automatic rollback gates.

<!--
Speaker Notes:
Start by stating the honesty boundary clearly. This deck presents deterministic chip physics models, five hardware family planners, and fail-closed governance contracts. No fabricated GPU benchmarks are shown, and `claims_allowed: false` stays locked until external hardware and human review gates clear.
-->""",
        # Slide 2
        f"""# The Memory Wall: Real Wires vs. Real Math Units

- A GPU chip multiplies numbers (`{h100['peak_fp16_tflops']}`–`{b200['peak_fp16_tflops']}` TFLOP/s) far faster than memory wires carry bytes (`{h100['hbm_bw_tb_s']}`–`{b200['hbm_bw_tb_s']}` TB/s).
- Writing one word at a time reads billions of stored model weights from main memory just to do tiny math on one word.
- Result on `{h100['id']}`: math units use only **{h100['b1_util_pct']}%** of peak speed and sit idle **{h100_idle_pct}%** of the time waiting for bytes.
- **What flips the limit:** Grouping many users or checking several guessed words per memory read raises math per byte past the balance point (**ridge point**: `{h100['ridge_flops_per_byte']}` FLOP/B on H100).

<!--
Speaker Notes:
Explain the physical chip directly with zero metaphors. Model weights sit in off-chip HBM memory, while math happens in on-chip tensor cores. Single-word generation moves huge byte volumes per math operation, leaving the math units waiting on memory wires 99%+ of the time until batching crosses the ridge point.
-->""",
        # Slide 3
        f"""# 2.5D Roofline Diagram Spec & Pinned Catalog

```text
  Achieved TFLOP/s (log)
    ^
    |  B200 Roof ({b200['peak_fp16_tflops']} TF)         ______________________  <- Math-Bound
    |                           /  Ridge = {b200['ridge_flops_per_byte']} FLOP/B
    |  H100 Roof ({h100['peak_fp16_tflops']} TF)      /   ______________________
    |                       /   /  Ridge = {h100['ridge_flops_per_byte']} FLOP/B
    |  Memory-Wire-Bound   /   /
    |  Slope = HBM BW     /   /   [B=1 Word Write sits left of ridge]
    |  (3.35 - 8.0 TB/s) /   /    [Prompt Read & High-B sit right of ridge]
    +--------------------------------------------------------------->
                          Math Operations per Byte Moved (FLOPs / Byte, log)
```

- **Catalog targets:** `{h100['id']}`, `{b200['id']}`, `{rtx5090['id']}`, `{m4['id']}`, `{thor['id']}`, `{m7['id']}`.
- **2.5D Z-axis layer:** Tracks hard memory size (`GB` or `KB`) and chip-to-chip cable speed (`GB/s`) to show when capacity or cables cap speed before math units do.

<!--
Speaker Notes:
Walk through the 2.5D roofline diagram spec. The horizontal axis is math operations done per byte moved, the vertical axis is achieved math speed, and the depth layer tracks hard memory capacity walls (such as 80 GB HBM or 256 KB MCU SRAM) and cross-chip wire speed. Every number comes straight from `platform/backend/app/config.py`.
-->""",
        # Slide 4
        f"""# Family 1 · `ElasticServe` (Serving)

- **Contract:** `rooflineos.serving.v1`
- **Problem & why it is hard:** Reserved memory blocks waste RAM, long prompts freeze active word writers, and busy traffic flips the chip from wire-bound to math-bound.
- **Physical change:** Split conversation memory into 16-token blocks (block-paged KV), trim local attention history (DuoAttention), separate prompt reading from word writing (PD disaggregation), and shut off extra word guessing once batch size reaches the cutoff (`b_spec_off={h100['b_spec_off']}` H100 / `{b200['b_spec_off']}` B200, hysteresis-gated speculative decoding).
- **Limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Compare always-on guessing vs cutoff-gated guessing below and above `b_spec_off` on a pinned GPU trace.

<!--
Speaker Notes:
Explain why static word guessing breaks under daily traffic swings. Below `b_spec_off`, extra guessed words use idle math units while waiting on memory wires. At or above `b_spec_off`, math units are already full, so checking rejected guesses delays every active user.
-->""",
        # Slide 5
        f"""# Family 2 · `BitSmith` (Quantization)

- **Contract:** `rooflineos.precision.v1`
- **Problem & why it is hard:** Moving 16-bit weights saturates memory wires, but rare 50x signal spikes ruin naive 4-bit rounding by stretching the scale and crushing normal weights to zero.
- **Physical change:** Shift spike scales onto weights (SmoothQuant), protect the salient 1% of channels (AWQ W4A16), keep spikes in a tiny rank-16 FP16 branch (SVDQuant W4A4), scale every 16 values separately (NVFP4 microscaling), and compare `2:4` structured zero patterns against CSR.
- **Limit:** `information` & `waiting_or_movement`.
- **Disproof test:** Compile a full-precision FP16/BF16 checkpoint (never pre-quantized GGUF) on a named chip; reject if held-out task scores drop outside tolerance or step bytes/latency fail to shrink.

<!--
Speaker Notes:
State the BitSmith evidence boundary clearly. The local profiler measures synthetic tensor MSE only (`task_quality_evaluated: false`, `claims_allowed: false`). Real approval requires compiling a full-precision checkpoint on target silicon and checking held-out task scores.
-->""",
        # Slide 6
        f"""# Family 3 · `TinyForge` (Edge/MCU)

- **Contract:** `rooflineos.edge.v1`
- **Target envelope:** `{m7['name']}` (`256 KB` SRAM / `1 MB` Flash) and `{thor['name']}`.
- **Problem & why it is hard:** Early image layers create pixel maps larger than `256 KB` working RAM, and bare-metal chips have no swap disk so crossing `256 KB` causes an instant crash.
- **Physical change:** Run early layers on small `4x4` spatial tiles at a time (MCUNetV2 patching), overwrite channel buffers in place with ahead-of-time code (TinyEngine AOT), and extract board-sized sub-networks from one parent network (OFA).
- **Limit:** `boundary_constraint` (hard SRAM crash wall).
- **Disproof test:** Run full-frame vs `4x4` patch binaries on a named MCU board or cycle-accurate emulator; fail if peak SRAM exceeds `256 KB` or loop deadlines slip.

<!--
Speaker Notes:
Contrast GPU slowdowns with microcontroller hard walls. On a 256 KB Cortex-M7, crossing peak working RAM does not slow execution down; the chip crashes immediately. Tile-by-tile scheduling trades tiny border recomputation to keep peak working bytes inside 256 KB SRAM.
-->""",
        # Slide 7
        f"""# Family 4 · `ClusterCoPilot` (Cluster)

- **Contract:** `rooflineos.training.v1`
- **Problem & why it is hard:** Unsharded optimizer states (`16 * params_b` GB) overflow single-GPU memory, while cross-server cables (`50` GB/s) are 18x–36x slower than intra-node NVLink (`{h100['nvlink_gbps']}`–`{b200['nvlink_gbps']}` GB/s).
- **Physical change:** Keep frequent per-layer splits inside one server's NVLink (Tensor Parallelism), push coarser stage handoffs and sharded optimizer states across inter-node links (Pipeline Parallelism + ZeRO-3/FSDP + Ring All-Reduce), and use 4-bit base weights plus rank-16 BF16 adapters (QLoRA) for single-GPU tuning.
- **Limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Run bounded baseline vs candidate multi-node training jobs on a pinned dataset split; reject if step time, network wait, convergence, or checkpoint recovery regresses.

<!--
Speaker Notes:
Highlight the physical cable speed ratio directly. Sending per-layer tensor all-reduces over 50 GB/s inter-node cables leaves every GPU waiting on network packets. Keeping tensor splits inside NVLink and sharding optimizer states fits per-GPU HBM without cross-node stalls.
-->""",
        # Slide 8
        f"""# Family 5 · `FastGen` (Visual)

- **Contract:** `rooflineos.visual.v1`
- **Problem & why it is hard:** High-resolution images and video create tens of thousands of tokens, so all-to-all `N^2` attention overflows `{rtx5090['id']}` (`32 GB`) memory and memory wire bandwidth.
- **Physical change:** Compress frames `32x`/`64x` instead of `8x` (DC-AE, cutting tokens `16x` and `N^2` pairs `256x`), swap Softmax for linear `O(N*d)` attention (SANA) or sparse `O(N log N)` video attention (Radial Attention), predict across 10 resolution scales (VAR/HART), and pack weights into 4 bits with a 16-bit spike branch (SVDQuant W4A4).
- **Limit:** `waiting_or_movement`.
- **Disproof test:** Run matched baseline vs candidate pipelines on a pinned prompt/clip set on a named GPU with blind human visual scoring; reject if motion stability or blind ratings drop outside tolerance.

<!--
Speaker Notes:
Stress that visual speedups without blind human visual checks are invalid. FastGen's acceptance contract requires a pinned clip set, a blind perceptual rubric, and logged reviewer disagreement before any quality claim is allowed.
-->""",
        # Slide 9
        f"""# Fail-Closed Preflight, Canary Rollback & Cross-Plane Wire

- **Preflight Gate (`production_preflight.py`):** 5 shared governance controls + 2 family controls (7 checks). Any missing control outputs `BLOCKED_FOR_PRODUCTION_ACCEPTANCE` with `claims_allowed: false`.
- **Governed Canary (`router_fleet.py`):** Pre-change snapshot -> candidate apply -> `/admin/status` + Prometheus `/metrics` latency check -> automatic rollback on any breach.
- **Cross-Plane Contracts:**
  - Atlas -> RooflineOS: `/?handoff_b64=<MissionSpec>` (SHA-256 source pinned)
  - RooflineOS -> Atlas: `/blind?drift_b64=<DriftProposal>` (blind curator review)

<!--
Speaker Notes:
Explain how the two repositories close the loop safely. Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends observed drift proposals back to Atlas via `?drift_b64=`. Neither side can auto-promote claims.
-->""",
        # Slide 10
        f"""# What This Deck Does Not Show (`claims_allowed: false`)

This deck presents **analytical chip physics models and governance contracts**—not measured production hardware benchmarks.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live GPU, MCU serial board, visual runtime, or multi-node cluster is attached in the local sandbox.
2. **`HOLD` Gate 2 — Production Auth & Signing:** No production IdP/JWKS issuer, governed asymmetric report signing keys, or HTTPS CSRF secret is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind visual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing engineering discipline. RooflineOS makes memory wire limits, capacity walls, and rollback gates explicit, while refusing to claim live hardware speedups until external silicon, production credentials, and independent human reviewers close all three HOLD gates.
-->""",
    ]

    frontmatter = """---
marp: true
theme: default
paginate: true
title: "RooflineOS Hardware-Track Keynote Deck"
description: "First-principles memory wall, 5 hardware families, fail-closed governance, and provenance boundaries (claims_allowed: false)."
---

"""
    return frontmatter + "\n\n---\n\n".join(slides) + "\n"


def verify_documents(whitepaper_text: str, deck_text: str) -> dict[str, Any]:
    errors: list[str] = []

    for label, text in (("whitepaper", whitepaper_text), ("keynote_deck", deck_text)):
        lowered = text.lower()
        for cliche in BANNED_CLICHES:
            if cliche in lowered:
                errors.append(f"{label}: contains banned cliche '{cliche}'")
        for analogy in BANNED_ANALOGIES:
            if analogy in lowered:
                errors.append(f"{label}: contains banned analogy '{analogy}'")
        for vague in BANNED_VAGUE_WORDS:
            if vague in lowered:
                errors.append(f"{label}: contains vague circular phrase '{vague}'")
        if "claims_allowed: false" not in lowered:
            errors.append(f"{label}: missing 'claims_allowed: false'")
        if re.search(r"claims_allowed[\"']?\s*[:=]\s*true", lowered):
            errors.append(f"{label}: contains forbidden 'claims_allowed: true'")
        for fam_name, _, _ in HARDWARE_FAMILIES:
            if fam_name not in text:
                errors.append(f"{label}: missing hardware family '{fam_name}'")

    # Check keynote slide count and speaker notes on every slide
    if not deck_text.startswith("---\n"):
        errors.append("keynote_deck: missing Marp/Reveal YAML frontmatter")
    else:
        parts = deck_text.split("\n---\n")
        # parts[0] is frontmatter block starting with '---\n'
        slides = parts[1:]
        if len(slides) != 10:
            errors.append(f"keynote_deck: expected 10 slides, found {len(slides)}")
        for idx, slide in enumerate(slides, start=1):
            if "Speaker Notes:" not in slide:
                errors.append(f"keynote_deck: slide {idx} missing 'Speaker Notes:'")

    if "What This Whitepaper Does Not Show" not in whitepaper_text:
        errors.append("whitepaper: missing 'What This Whitepaper Does Not Show' section")
    if "What This Deck Does Not Show" not in deck_text:
        errors.append("keynote_deck: missing 'What This Deck Does Not Show' slide")
    if "?handoff_b64=" not in whitepaper_text or "?drift_b64=" not in whitepaper_text:
        errors.append("whitepaper: missing cross-plane ?handoff_b64= / ?drift_b64= contract")

    return {
        "ok": len(errors) == 0,
        "claims_allowed": False,
        "banned_cliches_found": sum(
            1
            for text in (whitepaper_text.lower(), deck_text.lower())
            for c in BANNED_CLICHES
            if c in text
        ),
        "banned_analogies_found": sum(
            1
            for text in (whitepaper_text.lower(), deck_text.lower())
            for a in BANNED_ANALOGIES
            if a in text
        ),
        "vague_words_found": sum(
            1
            for text in (whitepaper_text.lower(), deck_text.lower())
            for v in BANNED_VAGUE_WORDS
            if v in text
        ),
        "whitepaper_path": str(WHITEPAPER_PATH),
        "deck_path": str(DECK_PATH),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and verify RooflineOS hardware-track conference briefs.")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify generated files for 0 analogies, 0 banned cliches, 0 vague circular words, and provenance invariants.",
    )
    args = parser.parse_args(argv)

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    whitepaper_text = build_whitepaper()
    deck_text = build_keynote_deck()

    WHITEPAPER_PATH.write_text(whitepaper_text, encoding="utf-8")
    DECK_PATH.write_text(deck_text, encoding="utf-8")

    if args.verify:
        disk_wp = WHITEPAPER_PATH.read_text(encoding="utf-8")
        disk_deck = DECK_PATH.read_text(encoding="utf-8")
        report = verify_documents(disk_wp, disk_deck)
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1

    print(
        json.dumps(
            {
                "generated": [str(WHITEPAPER_PATH), str(DECK_PATH)],
                "claims_allowed": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
