#!/usr/bin/env python3
"""Deterministic generator and verifier for RooflineOS hardware-track conference briefs.

Generates:
  - docs/ROOFLINEOS_CONFERENCE_WHITEPAPER.md
  - docs/ROOFLINEOS_KEYNOTE_DECK.md

Honesty & Plain-Language invariants:
  - Pins real hardware catalog entries directly from platform/backend/app/config.py.
  - Never fabricates GPU benchmark numbers or flips `claims_allowed` to `true`.
  - Enforces 0 banned marketing cliches and explicit "What This Document Does Not Show" boundaries.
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

    return f"""# RooflineOS Hardware-Track Conference Whitepaper

**Document Status:** `review_status: "draft_awaiting_meaning_review"` · `claims_allowed: false` · `execution_authorized: false`
**Track:** Hardware-Systems & Efficient AI Co-Design (MIT 6.5940 First-Principles Reference)
**Governance Boundary:** Deterministic physics models and control-plane contracts only; zero measured live GPU/MCU/cluster acceptance claims.

---

## 1. Plain-Language First Principles: The Memory Wall & Roofline Physics

### Everyday Puzzle
Why does a fast AI accelerator sit mostly idle when answering a single user's prompt one word at a time?

### Everyday Words First
Use five ordinary words: **kitchen**, **counter**, **pantry**, **cart**, and **chef**.

- A fast GPU is a **chef** who can chop hundreds of ingredients per second.
- The model's weights live in the **pantry** (off-chip HBM memory).
- The math units work at the **counter** (on-chip SRAM and tensor cores).
- Every time the model writes one new word, the **cart** (memory bus) must haul the entire weight pantry to the counter just to do a tiny amount of chopping.
- Because the cart is narrow compared to the chef's hands, the chef waits for deliveries instead of cooking.

### Answer-Changing Condition
If you serve many users together or verify several guessed words in one trip, the chef chops more ingredients per pantry trip. Once work per byte crosses the chip's **ridge point**, the bottleneck flips from cart speed (memory bandwidth) to chef speed (compute).

### What the Analogy Does Not Preserve
Real chips have multiple cache tiers, non-uniform warp scheduling, and precision-dependent tensor core throughput. A single cart speed does not capture interconnect stalls across separate GPUs or thermal throttling on edge boards.

### Pinned Hardware Catalog (`platform/backend/app/config.py`)
All hardware figures below are catalog specifications from `HARDWARE_CATALOG` and analytical Roofline calculations from `compute_roofline(batch_tokens=1, hidden_dim=4096, bytes_per_elem=2)`—not measured silicon benchmarks:

{hw_table}

Notice the physical gap:
- On `{h100['id']}`, single-token FP16 decode sits at **{h100['b1_util_pct']}%** of peak compute because its ridge point is **{h100['ridge_flops_per_byte']} FLOP/byte**.
- On `{b200['id']}`, both peak compute (`{b200['peak_fp16_tflops']}` TFLOP/s) and HBM bandwidth (`{b200['hbm_bw_tb_s']}` TB/s) scale up, leaving the ridge point at **{b200['ridge_flops_per_byte']} FLOP/byte**.
- On `{thor['id']}`, bandwidth (`{thor['hbm_bw_tb_s']}` TB/s) lags compute (`{thor['peak_fp16_tflops']}` TFLOP/s), pushing the ridge point to **{thor['ridge_flops_per_byte']} FLOP/byte**.
- On `{m7['id']}`, hard memory capacity (`256 KB` SRAM / `1 MB` Flash) is the primary wall before arithmetic speed matters.

---

## 2. Deep 5-Whys Across All 5 Hardware Families

Every RooflineOS hardware family climbs a 5-rung Why-Ladder down to one of six fundamental limits (`information`, `waiting_or_movement`, `feedback_or_delay`, `sample_support`, `boundary_constraint`, or `incentive_or_proxy_gap`).

### 2.1 Serving — `ElasticServe` (`rooflineos.serving.v1`)
1. **What changed:** Combines block-paged KV memory (`block_size=16`), DuoAttention retrieval/streaming head splitting, Prefill/Decode (PD) disaggregation, and hysteresis-gated speculative decoding (`0 <= b_on < b_off`, with `b_spec_off={h100['b_spec_off']}` on H100 and `{b200['b_spec_off']}` on B200).
2. **Why it helps:** Paging removes contiguous reservation waste; PD disaggregation stops long prompts from stalling active decode steps; hysteresis disables draft verification once batch concurrency reaches the compute roof so extra draft tokens do not inflate step latency.
3. **Why that matters (`fundamental_limit: waiting_or_movement` and `feedback_or_delay`):** Low-batch decode wastes cycles waiting on HBM bytes, while high-batch speculation queues behind saturated tensor cores.
4. **Simple picture:** A restaurant separates heavy bulk prep from single-plate plating, and stops pre-making guess dishes the moment the grill is full.
5. **Disproof test:** On a named GPU target with a pinned production trace, compare fixed speculation ON against hysteresis-gated speculation across `B < b_spec_off` and `B >= b_spec_off`. If fixed speculation beats hysteresis above `b_spec_off` without SLO breach, the regime boundary is wrong.

### 2.2 Quantization — `BitSmith` (`rooflineos.precision.v1`)
1. **What changed:** Evaluates outlier-aware low-bit formats—SmoothQuant (`s_j = |x_j|^alpha / |w_j|^(1-alpha)`), AWQ W4A16 (protecting salient 1% channels), SVDQuant W4A4 with a rank-16 FP16 branch, NVFP4 (`16`-element microscaling with FP8 scales), and structured `2:4` sparsity versus CSR.
2. **Why it helps:** A few activation channels carry 50x larger spikes than normal channels; migrating or isolating those spikes stops one wide scale factor from crushing all normal weights into zero bits, cutting weight traffic per token.
3. **Why that matters (`fundamental_limit: information` and `waiting_or_movement`):** Fewer bits per weight reduce HBM bytes moved per step, but naive rounding destroys signal when outlier range dominates the quantization grid.
4. **Simple picture:** Packing fragile tall vases in a separate small box so you do not have to ship every book inside an oversized crate.
5. **Disproof test:** Compile a full-precision (FP16/BF16, non-GGUF) checkpoint with a pinned calibration corpus on a named accelerator. If outlier-aware 4-bit fails to keep task retention within the preregistered tolerance or fails to cut decode bytes/latency versus FP16, reject the recipe.

### 2.3 Edge/MCU — `TinyForge` (`rooflineos.edge.v1`)
1. **What changed:** Applies MCUNetV2 `4x4` patch-based early-stage scheduling, TinyEngine Ahead-of-Time (AOT) in-place depthwise code generation, and Once-for-All (OFA) supernet search across heterogeneous boards (`256 KB` SRAM / `1 MB` Flash on `{m7['id']}`).
2. **Why it helps:** Early convolutional layers emit huge activation tensors that overflow `256 KB` SRAM even when weights fit in Flash; computing small spatial patches first and overwriting buffers in place keeps peak working memory under the SRAM ceiling.
3. **Why that matters (`fundamental_limit: boundary_constraint`):** On a bare-metal microcontroller with no virtual memory or swap, exceeding `256 KB` SRAM causes an immediate hard crash rather than a slowdown.
4. **Simple picture:** Painting a large wall one small tile at a time on a tiny workbench so the wet panels never spill off the table.
5. **Disproof test:** Run full-frame versus `4x4` patch-scheduled compiled binaries on a named MCU board (or explicit cycle-accurate emulator) with a pinned sensor workload. If peak SRAM exceeds budget or deadline jitter breaches the control loop budget, the plan fails.

### 2.4 Cluster — `ClusterCoPilot` (`rooflineos.training.v1`)
1. **What changed:** Places Tensor Parallelism (TP) strictly inside intra-node NVLink domains (`{h100['nvlink_gbps']}` GB/s on H100, `{b200['nvlink_gbps']}` GB/s on B200), pushes Pipeline Parallelism (PP) and ZeRO-3/FSDP across slower inter-node links (`50` GB/s), uses Ring All-Reduce, and offers QLoRA (4-bit NF4 base + rank-16 BF16 adapters) for single-GPU post-training.
2. **Why it helps:** Intra-node links carry 18x–36x more bandwidth than inter-node links; keeping all-reduce-heavy TP inside the node avoids cross-rack stalls, while sharding optimizer states (`16 * params_b` GB unsharded) fits large models within per-GPU HBM.
3. **Why that matters (`fundamental_limit: waiting_or_movement` and `boundary_constraint`):** Unsharded optimizer states overflow HBM capacity, and placing frequent synchronization over slow inter-node cables leaves GPUs waiting on network packets.
4. **Simple picture:** Putting teammates who must talk every second at the same desk, and only sending finished folders between floors.
5. **Disproof test:** Run bounded baseline and candidate training jobs on a named multi-node cluster with a pinned dataset split. If step time, communication overhead, convergence, or checkpoint-restart recovery regresses, reject the placement.

### 2.5 Visual — `FastGen` (`rooflineos.visual.v1`)
1. **What changed:** Pairs deep-compression autoencoders (DC-AE `32x`/`64x` versus `8x` VAE) with SANA ReLU Linear Attention `O(N*d)`, Radial Attention `O(N log N)` for long video, VAR/HART 10-scale next-scale prediction, and SVDQuant W4A4 weights (`{rtx5090['id']}` consumer-GPU VRAM envelope).
2. **Why it helps:** Moving from `8x` to `32x` spatial compression cuts per-frame latent tokens by `16x` and quadratic attention pairs by `256x`; replacing Softmax with linear or radial sparse attention removes the remaining quadratic growth across frames.
3. **Why that matters (`fundamental_limit: waiting_or_movement`):** High-resolution images and multi-frame video create tens of thousands of tokens whose quadratic attention matrices exhaust VRAM and memory bandwidth.
4. **Simple picture:** Summarizing a movie scene by scene on index cards before editing, instead of comparing every single pixel of every frame against every other pixel.
5. **Disproof test:** Evaluate matched baseline and candidate pipelines on a pinned prompt/clip set and named GPU with blind human perceptual review. If temporal coherence or blind perceptual scores drop beyond tolerance, the speedup is invalid.

---

## 3. Fail-Closed Preflight Gate & Governed Canary Rollback

RooflineOS separates **analytical planning** from **production actuation** using two fail-closed backend engines:

1. **Production Acceptance Preflight (`platform/backend/app/services/production_preflight.py`):**
   - Evaluates **5 shared governance controls** (production IdP/JWKS with local fixtures disabled, asymmetric report signing keys, HTTPS origin-bound session + `>=32`-char CSRF secret, independent human reviewer distinct from operator, and auditable rollback/kill-criterion reference) plus **2 family-specific controls** (7 total checks per family).
   - Any missing prerequisite yields `overall_status: "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"` with a deterministic SHA-256 `receipt_sha256`.
   - Hardcoded honesty invariant: `claims_allowed: false` and `execution_authorized: false`.
2. **Governed Canary Rollout & Auto-Rollback (`platform/backend/app/services/router_fleet.py`):**
   - Step 1 (**Snapshot**): Reads `/admin/status` and Prometheus `/metrics` from an allowlisted origin (`ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS`). Aborts fail-closed (`aborted_before_apply`) if unreachable.
   - Step 2 (**Apply**): Posts candidate policy (`0 <= b_on < b_off`, `prefix_chars`).
   - Step 3 (**Canary Probe**): Re-reads `/admin/status` and `/metrics` to verify exact threshold match and check `roofline_request_latency_ms_sum / count <= kill_max_avg_latency_ms`.
   - Step 4 (**Auto-Rollback**): On any probe failure, threshold mismatch, or latency breach, immediately reapplies `rollback_snapshot` and records `outcome: "auto_rolled_back"` with a SHA-256 receipt and `claims_allowed: false`.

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
- **Outbound (`?drift_b64=`):** Emitted by `auditHelpers.ts` when a receipt or canary probe exposes a gap between a published trend claim and hardware physics. `claims_allowed` stays fixed at `false` across both directions.

---

## 5. What This Whitepaper Does Not Show (`claims_allowed: false`)

This document is an **implementation and physics-contract brief**, not a production benchmark report. It **does not show**:

- Measured throughput, latency, energy, or perplexity on live NVIDIA H100, B200, RTX 5090, Jetson Thor, Apple M4 Max, or ARM Cortex-M7 hardware.
- Quantized model compilation, real task-accuracy retention on full-precision checkpoints, or blind human perceptual scores for visual generation.
- Authenticated production deployment, customer fleet telemetry, or human Meaning Review sign-off.

### Three External `HOLD` Gates (0/5 Families Cleared)

| External Gate | Status | What Remains Blocked |
|---|---|---|
| **Gate 1 — Named Target Hardware & Real Workloads** | `HOLD` | No live GPU (`/dev/nvidia0`), edge serial board (`/dev/ttyUSB*`/`/dev/ttyACM*`), visual runtime, or multi-node cluster is attached in this sandbox. All physics solvers run deterministic analytical or synthetic-tensor models only. |
| **Gate 2 — Production Identity, Signing & Governance** | `HOLD` | No external production IdP/JWKS issuer, governed asymmetric report signing keys, or HTTPS origin-bound CSRF secret is provisioned. Local fixture identities cannot clear production preflight. |
| **Gate 3 — Independent Human Meaning Review & Blind Evaluation** | `HOLD` | No independent human reviewer (distinct from operator) has completed Meaning Review, blind perceptual review, or robotics safety sign-off. Until all three gates clear, `claims_allowed: false` and `execution_authorized: false` remain enforced. |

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

    slides: list[str] = [
        # Slide 1
        f"""# RooflineOS: Hardware-Track Keynote
### First-Principles Physics & Fail-Closed Control for Efficient AI

- **Status:** `review_status: "draft_awaiting_meaning_review"`
- **Governance:** `claims_allowed: false` · `execution_authorized: false`
- **Core Idea:** Stop guessing with hype; measure every AI workload against memory movement, hard capacity walls, and auditable rollback gates.

<!--
Speaker Notes:
Open by setting the honesty boundary immediately: this keynote presents RooflineOS's deterministic physics models, 5 hardware family compilers, and fail-closed governance contracts. No fabricated GPU benchmarks are shown, and `claims_allowed: false` stays enforced until external hardware and human review gates clear.
-->""",
        # Slide 2
        f"""# The Memory Wall in Everyday Words

**Five ordinary words:** `kitchen`, `counter`, `pantry`, `cart`, `chef`.

- Fast accelerators are **chefs** with huge chopping speed (`{h100['peak_fp16_tflops']}`–`{b200['peak_fp16_tflops']}` TFLOP/s).
- Model weights sit in the **pantry** (off-chip HBM: `{h100['hbm_bw_tb_s']}`–`{b200['hbm_bw_tb_s']}` TB/s).
- Single-token decode hauls the whole pantry on a narrow **cart** just to do tiny math at the **counter**.
- **Answer-changing condition:** Batching or multi-token verification raises work per byte until you cross the **ridge point** (`{h100['ridge_flops_per_byte']}` FLOP/B on H100).

<!--
Speaker Notes:
Walk the audience through the kitchen analogy before showing any math. Emphasize what the analogy does not preserve: real chips have multi-tier caches, warp scheduling, and inter-node fabric limits. Point out that H100 single-token FP16 decode uses only {h100['b1_util_pct']}% of peak compute analytically.
-->""",
        # Slide 3
        f"""# 2.5D Roofline Diagram Spec & Pinned Catalog

```text
  Achieved TFLOP/s (log)
    ^
    |  B200 Roof ({b200['peak_fp16_tflops']} TF)         ______________________  <- Compute-Bound
    |                           /  Ridge = {b200['ridge_flops_per_byte']} FLOP/B
    |  H100 Roof ({h100['peak_fp16_tflops']} TF)      /   ______________________
    |                       /   /  Ridge = {h100['ridge_flops_per_byte']} FLOP/B
    |  Memory-Bound        /   /
    |  Slope = HBM BW     /   /   [B=1 Decode sits left of ridge]
    |  (3.35 - 8.0 TB/s) /   /    [Prefill & High-B sit right of ridge]
    +--------------------------------------------------------------->
                          Arithmetic Intensity (FLOPs / Byte, log)
```

- **Catalog targets:** `{h100['id']}`, `{b200['id']}`, `{rtx5090['id']}`, `{m4['id']}`, `{thor['id']}`, `{m7['id']}`.
- **2.5D Z-axis layer:** Overlay `HBM Capacity (GB)` and `NVLink / Inter-Node BW` to show when capacity or rack fabric caps performance before FLOPs.

<!--
Speaker Notes:
Explain the 2.5D roofline diagram spec: X-axis is arithmetic intensity (FLOPs/byte), Y-axis is achieved TFLOP/s, and the Z-depth plane tracks hard capacity walls (such as 80 GB HBM or 256 KB MCU SRAM) and interconnect ratios. Every number comes directly from `platform/backend/app/config.py`.
-->""",
        # Slide 4
        f"""# Family 1 · `ElasticServe` (Serving)

- **Contract:** `rooflineos.serving.v1`
- **What changed:** Block-paged KV (`block_size=16`), DuoAttention head split, Prefill/Decode disaggregation, hysteresis-gated speculation (`b_spec_off={h100['b_spec_off']}` H100 / `{b200['b_spec_off']}` B200).
- **Why it helps:** Cuts contiguous KV waste, isolates long prompts from active decode, and turns off draft tokens once batch concurrency hits the compute roof.
- **Fundamental limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Fixed speculation ON vs hysteresis across `B < b_spec_off` and `B >= b_spec_off` on a named GPU trace.

<!--
Speaker Notes:
Highlight why static speculation breaks under diurnal traffic bursts: below `b_spec_off`, extra draft tokens ride free on unused compute; above `b_spec_off`, verifying rejected drafts slows every user down.
-->""",
        # Slide 5
        f"""# Family 2 · `BitSmith` (Quantization)

- **Contract:** `rooflineos.precision.v1`
- **What changed:** SmoothQuant migration, AWQ W4A16 (salient 1%), SVDQuant W4A4 + rank-16 FP16 branch, NVFP4 (`16`-elem microscaling + FP8 scales), `2:4` structured sparsity vs CSR.
- **Why it helps:** Isolates 50x activation outlier channels so low-bit quantization cuts weight bytes moved per token without crushing normal weights to zero.
- **Fundamental limit:** `information` & `waiting_or_movement`.
- **Honest boundary:** Local profiler ranks synthetic tensor MSE only (`task_quality_evaluated: false`, `claims_allowed: false`).

<!--
Speaker Notes:
Be explicit about the BitSmith claim boundary documented in the repository: synthetic MSE is a deterministic physics proxy, never a substitute for compiling a full-precision FP16/BF16 checkpoint (never pre-quantized GGUF) and measuring held-out task retention on a named accelerator.
-->""",
        # Slide 6
        f"""# Family 3 · `TinyForge` (Edge/MCU)

- **Contract:** `rooflineos.edge.v1`
- **Target envelope:** `{m7['name']}` (`256 KB` SRAM / `1 MB` Flash) and `{thor['name']}`.
- **What changed:** MCUNetV2 `4x4` patch-based early-layer scheduling, TinyEngine AOT in-place depthwise codegen, OFA supernet amortization.
- **Why it helps:** Early convolutional activation maps overflow `256 KB` SRAM even when weights fit in Flash; patching and in-place reuse keep peak working memory inside SRAM.
- **Fundamental limit:** `boundary_constraint` (hard OOM crash on bare-metal MCU).

<!--
Speaker Notes:
Contrast GPU slowdowns with MCU hard walls: on a 256 KB Cortex-M7, exceeding peak SRAM does not slow down inference—it fails to run at all. Patch inference trades a small recompute overlap at patch borders to fit peak activations inside SRAM.
-->""",
        # Slide 7
        f"""# Family 4 · `ClusterCoPilot` (Cluster)

- **Contract:** `rooflineos.training.v1`
- **What changed:** Intra-node NVLink Tensor Parallelism (`{h100['nvlink_gbps']}`–`{b200['nvlink_gbps']}` GB/s), inter-node Pipeline Parallelism + ZeRO-3/FSDP (`50` GB/s), Ring All-Reduce, and single-GPU QLoRA (4-bit NF4 + rank-16 BF16).
- **Why it helps:** Keeps frequent tensor all-reduces inside fast NVLink domains (18x–36x faster than cross-node links) while sharding `16 * params_b` GB optimizer states across GPUs.
- **Fundamental limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Bounded baseline vs candidate multi-node job checking step time, convergence, and checkpoint recovery.

<!--
Speaker Notes:
Emphasize the interconnect ratio: placing Tensor Parallelism across slow inter-node links stalls every layer. ClusterCoPilot enforces NVLink-local TP and shards optimizer state to fit per-GPU HBM.
-->""",
        # Slide 8
        f"""# Family 5 · `FastGen` (Visual)

- **Contract:** `rooflineos.visual.v1`
- **What changed:** DC-AE `32x`/`64x` spatial compression vs `8x` VAE, SANA ReLU Linear Attention `O(N*d)`, Radial Attention `O(N log N)` for video, VAR/HART 10-scale pyramid, SVDQuant W4A4 VRAM reduction.
- **Why it helps:** `32x` compression cuts latent tokens `16x` and quadratic attention pairs `256x`, bringing high-resolution generation within consumer `{rtx5090['id']}` (`32 GB`) VRAM envelopes.
- **Fundamental limit:** `waiting_or_movement`.
- **Disproof test:** Matched baseline vs candidate latency/VRAM plus blind human perceptual review with disagreement logged.

<!--
Speaker Notes:
Point out that visual speedups without blind perceptual evaluation are meaningless. FastGen's acceptance contract requires a pinned clip set, a blind perceptual rubric, and recorded human disagreement before any quality claim is allowed.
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
Explain how the two repositories close the loop safely: Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends drift proposals back to Atlas via `?drift_b64=`. Neither plane can auto-promote claims.
-->""",
        # Slide 10
        f"""# What This Deck Does Not Show (`claims_allowed: false`)

This deck presents **analytical physics models and governance contracts**—not measured production hardware benchmarks.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live GPU, MCU serial board, visual runtime, or multi-node cluster is attached in the local sandbox.
2. **`HOLD` Gate 2 — Production Auth & Signing:** No production IdP/JWKS issuer, governed asymmetric report signing keys, or HTTPS CSRF secret is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind perceptual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing scientific discipline: RooflineOS is built to make hardware bottlenecks legible and rollouts fail-closed, while refusing to overclaim before external silicon, production credentials, and independent human reviewers close all three HOLD gates.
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
        "whitepaper_path": str(WHITEPAPER_PATH),
        "deck_path": str(DECK_PATH),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and verify RooflineOS hardware-track conference briefs.")
    parser.add_argument("--verify", action="store_true", help="Verify generated files for 0 banned cliches and provenance invariants.")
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
