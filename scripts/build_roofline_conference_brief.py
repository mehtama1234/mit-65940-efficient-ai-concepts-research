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
**Governance Boundary:** Deterministic chip-physics math models and safety-gate contracts only. Zero measured live AI chip, sensor board, or server cluster speed claims.

---

## 1. Plain-Language First Principles: The Memory Wall & Roofline Physics

### The Core Hardware Problem
Why does a fast AI chip sit almost completely empty when writing an answer for one person, one word at a time?

### What Actually Happens Inside the Chip
An AI program stores billions of fixed numbers (called weights) and multiplies them with your text or image to pick the next word or pixel.

- Inside an AI chip, there is a **large storage area** that holds those billions of numbers (high-bandwidth main memory, or HBM), a **fast calculator** that multiplies them (tensor math units) sitting next to a tiny fast scratchpad (on-chip static memory, or SRAM), and **wires** connecting the storage area to the calculator.
- Each stored number normally takes 16 binary digits, or 2 bytes of data (16-bit floating-point format, or FP16). The wires between the storage area and the calculator can carry only a fixed number of bytes each second (memory bandwidth).
- To write just **one** new word, the chip must carry all those billions of numbers over the wires from the storage area to the calculator, multiply them once, and pick one word. For the next word, it carries all those billions of numbers over the wires all over again.
- On `{h100['id']}`, the calculator can multiply numbers **{h100['ridge_flops_per_byte']}** times faster than the wires can carry each byte (about 295 math operations for every byte carried). So when writing one word at a time for one person, the calculator uses only **{h100['b1_util_pct']}%** of its top speed and sits empty **{h100_idle_pct}%** of the time waiting for numbers to arrive.

### What Changes the Bottleneck
If the chip writes words for many people at the same time, or checks several guessed words in one pass, it carries the billions of stored numbers over the wires only once and reuses them for many multiplications. Once the math operations done per byte carried cross the chip's balance point (called the **ridge point**), the speed limit flips from wire carrying speed (memory bandwidth) to calculator multiplying speed (compute throughput).

### What Simple Single-Chip Math Leaves Out
Real chips also have several small on-chip temporary storage layers (caches), limits on how quickly instructions start, and different multiplying speeds for different number sizes. Single-chip wire speed also does not capture slower cables connecting separate chips or heat limits on small battery-powered boards.

### Pinned Hardware Catalog (`platform/backend/app/config.py`)
All numbers below come directly from `HARDWARE_CATALOG` and deterministic calculations from `compute_roofline(batch_tokens=1, hidden_dim=4096, bytes_per_elem=2)`. They are catalog specs and analytical models, not measured silicon benchmarks.

How to read each column:
- **Peak FP16 (TFLOP/s):** Top calculator speed in trillions of 16-bit math operations per second.
- **Memory BW (TB/s):** Wire carrying speed in trillions of bytes moved per second from storage to calculator.
- **Ridge Point (FLOP/B):** Math operations needed per byte carried before the calculator stops waiting on wires.
- **Memory (GB):** Total chip storage size in billions of bytes (`0.00025` GB equals `256` KB on a tiny sensor chip).
- **NVLink (GB/s):** Speed of fast cables linking chips inside one server in billions of bytes per second (`0.0` means a standalone chip).
- **`b_spec_off`:** Active user count where extra word guessing turns off because the calculator is already full.
- **B=1 Util (%):** Share of top calculator speed used when writing one word for one person (`batch_tokens=1`).

{hw_table}

What these catalog numbers show directly:
- On `{h100['id']}`, writing one word in 16-bit format uses only **{h100['b1_util_pct']}%** of top calculator speed because the chip needs **{h100['ridge_flops_per_byte']} math operations per byte** carried to keep its calculator busy.
- On `{b200['id']}`, both top calculator speed (`{b200['peak_fp16_tflops']}` TFLOP/s) and wire carrying speed (`{b200['hbm_bw_tb_s']}` TB/s) increase together, placing its balance point at **{b200['ridge_flops_per_byte']} math operations per byte**.
- On `{thor['id']}`, wire carrying speed (`{thor['hbm_bw_tb_s']}` TB/s) is much smaller relative to top calculator speed (`{thor['peak_fp16_tflops']}` TFLOP/s), pushing its balance point up to **{thor['ridge_flops_per_byte']} math operations per byte**.
- On `{m7['id']}`, total chip storage size (`256 KB` working memory and `1 MB` permanent storage) is the hard wall long before calculator speed matters.

---

## 2. Deep 5-Whys Across All 5 Hardware Families

Every RooflineOS hardware family traces its design down to one of six hard physical or system limits: `information` (rounding away real signal), `waiting_or_movement` (time spent carrying bytes over wires or cables), `feedback_or_delay` (extra waiting caused by traffic queues), `sample_support` (too few real examples to verify quality), `boundary_constraint` (a hard physical storage wall that crashes the chip if crossed), or `incentive_or_proxy_gap` (optimizing an easy proxy score instead of real user quality).

### 2.1 Serving — `ElasticServe` (`rooflineos.serving.v1`)
1. **Why this is a problem:** Running live chats for many users wastes chip storage and causes sudden pauses. Each chat saves short-term notes of earlier words so the program does not re-read the whole chat from the beginning. Reserving one giant fixed space for each user's longest possible chat leaves large empty gaps in chip storage. Mixing long incoming documents with one-word-at-a-time replies freezes active chats while the long document finishes reading.
2. **Why it is hard:** Live traffic changes every minute. When only a few people are chatting, the calculator sits empty waiting for stored numbers to arrive over the wires. When many people chat at once, the calculator fills up completely. Any fixed serving rule that speeds up quiet hours will overload the calculator during busy hours.
3. **What physically changes and why it works:**
   - Break each chat's saved short-term notes of earlier words into small fixed-size pieces of 16 words each, so unused pieces are shared across users instead of sitting empty inside reserved spaces (block-paged KV memory, `block_size=16`).
   - Keep full saved word history only for the few internal look-back readers that actually search far back in a chat, while trimming older words for readers that only look at recent words, cutting the bytes carried over wires on every new word (DuoAttention retrieval/streaming head splitting).
   - Run heavy full-document reading and single-word reply writing on separate groups of chips so a long incoming prompt never freezes active users (Prefill/Decode disaggregation).
   - Have a tiny helper model guess a few upcoming words and let the main chip check them together only while active users stay below the chip's cutoff (`b_spec_off={h100['b_spec_off']}` on H100 and `{b200['b_spec_off']}` on B200). Turn guessing off at that cutoff, and require traffic to drop lower before turning it back on (`0 <= b_on < b_off`), so checking wrong guesses never delays real users when the calculator is full (hysteresis-gated speculative decoding).
4. **Which fundamental limit it hits (`waiting_or_movement` and `feedback_or_delay`):** Low-user serving stalls waiting for bytes to cross memory wires, while busy-hour guessing queues behind full calculators and raises reply delay.
5. **What test proves it wrong:** On a named AI chip running a pinned live-traffic trace, compare always-on word guessing against cutoff-gated guessing below `b_spec_off` and at or above `b_spec_off`. If always-on guessing beats cutoff-gated guessing at or above `b_spec_off` without breaking reply-time limits, the cutoff boundary is wrong.

### 2.2 Quantization — `BitSmith` (`rooflineos.precision.v1`)
1. **Why this is a problem:** Carrying billions of 16-binary-digit (16-bit) stored numbers over the wires for every written word clogs the wires. Storing each number with 4 binary digits instead of 16 cuts the data carried over the wires by 4x, which cuts wire waiting time directly.
2. **Why it is hard:** A tiny share of live numbers flowing through the program jump 50x larger than normal numbers. If you stretch one shared 4-bit number range across both normal numbers and those rare huge spikes, the normal numbers round down to zero and ruin the AI's answers.
3. **What physically changes and why it works:**
   - Divide the largest live flowing numbers down before rounding and multiply the matching stored numbers up by the same factor (`s_j = |x_j|^alpha / |w_j|^(1-alpha)`), shrinking the worst spikes before converting to 4-bit or 8-bit storage (SmoothQuant).
   - Find the most important 1% of stored number columns and scale them up before 4-bit rounding so key values keep fine spacing while 99% of stored numbers shrink to 4 bits (AWQ W4A16).
   - Pull the rare huge numbers into a tiny separate 16-bit list of 16 paired columns so they do not ruin the rounding of the normal 4-bit stored numbers and 4-bit flowing numbers (rank-16 FP16 branch, SVDQuant W4A4).
   - Give every tiny group of 16 numbers its own 8-bit scale factor so one huge number only affects 15 neighbors instead of thousands (NVFP4 microscaling), and compare chip-friendly patterns that zero out exactly 2 out of every 4 numbers (`2:4` structured sparsity) against general zero-skipping tables that add extra address-lookup overhead (CSR).
4. **Which fundamental limit it hits (`information` and `waiting_or_movement`):** Using fewer binary digits per number carries fewer bytes over memory wires, but rounding throws away real signal whenever rare huge spikes dominate the number grid.
5. **What test proves it wrong:** Start from a full-precision 16-bit model file (FP16/BF16, never a pre-shrunk GGUF file) and shrink it with a pinned sample dataset on a named chip. If outlier-protected 4-bit numbers drop held-out test scores outside the allowed limit, or fail to cut bytes moved and per-word delay compared to 16-bit numbers, reject the format.

### 2.3 Edge/MCU — `TinyForge` (`rooflineos.edge.v1`)
1. **Why this is a problem:** Tiny sensor chips inside cameras, wearables, and small robots have almost no working memory. For example, `{m7['id']}` has only `256 KB` of working memory (SRAM) and `1 MB` of permanent storage (flash). Even when a small AI model's stored numbers fit inside `1 MB` of permanent storage, its first few photo-processing steps create temporary pixel grids larger than `256 KB` of working memory.
2. **Why it is hard:** A bare sensor chip has no backup disk to spill extra data onto. If peak working memory crosses `256 KB` by even one byte, the program crashes immediately instead of slowing down.
3. **What physically changes and why it works:**
   - Process the first few heavy photo steps in small `4x4` pixel squares at a time instead of the whole photo at once, keeping temporary numbers small enough to fit inside `256 KB` of working memory (MCUNetV2 patch-based scheduling).
   - Generate fixed machine instructions ahead of time that overwrite each finished color channel in place during single-channel image filters, removing extra temporary copies (TinyEngine AOT in-place codegen).
   - Train one shared parent network and extract smaller sub-networks sized to each board's exact working memory, permanent storage, and timing budget, from tiny `{m7['id']}` sensors up to `{thor['id']}` robotics boards (Once-for-All supernet search).
4. **Which fundamental limit it hits (`boundary_constraint`):** Hard physical working memory capacity is a strict wall; crossing `256 KB` causes an immediate out-of-memory crash on bare sensor silicon.
5. **What test proves it wrong:** Run full-photo binaries against `4x4` square-scheduled binaries on a named sensor board (or explicit cycle-accurate simulator) with a pinned camera workload. If peak working memory exceeds `256 KB` or frame-to-frame timing misses the control-loop deadline, the build fails.

### 2.4 Cluster — `ClusterCoPilot` (`rooflineos.training.v1`)
1. **Why this is a problem:** Teaching (training) a large AI model does not fit on one chip. During training, the chip must hold the billions of stored model numbers, the error signals showing how to nudge each number (gradients), and the running update history used to steer learning (optimizer states). Holding all three in full takes roughly `16 * params_b` GB of storage, overflowing `80 GB` or `192 GB` on one chip. Splitting training across multiple server machines adds heavy data traffic over cables between chips.
2. **Why it is hard:** Short wires linking chips inside one server box (NVLink: `{h100['nvlink_gbps']}` GB/s on H100 and `{b200['nvlink_gbps']}` GB/s on B200) carry 18x to 36x more bytes per second than network cables linking separate server boxes (`50` GB/s). If a training split forces chips to sum up and share results after every single layer over `50` GB/s cross-server cables, every calculator sits empty waiting for network packets.
3. **What physically changes and why it works:**
   - Keep frequent per-layer splitting strictly inside one server box's fast chip-to-chip wires so heavy sum-and-share steps (all-reduce) never touch slow cables between servers (intra-node Tensor Parallelism, or TP).
   - Send only coarser stage-to-stage handoffs and split-up training history across the slower `50` GB/s cables between servers (Pipeline Parallelism, or PP, and ZeRO-3/FSDP), and pass error-signal chunks around a closed loop of chips so every cable stays busy without waiting at one central chip (Ring All-Reduce).
   - When adapting a model on a single chip, freeze the original billions of numbers in compact 4-bit storage and train only small 16-bit add-on adjustment tables (rank-16 BF16 adapters), keeping total storage inside one chip's memory (QLoRA).
4. **Which fundamental limit it hits (`waiting_or_movement` and `boundary_constraint`):** Full training history overflows one chip's storage capacity, and sending frequent per-layer sync traffic over slow cross-server cables leaves calculators empty waiting for network bytes.
5. **What test proves it wrong:** Run bounded baseline and candidate training jobs on a named multi-server cluster with a pinned dataset split. If step time, time waiting on cables, learning error drop, or recovery after a saved checkpoint restart gets worse, reject the placement plan.

### 2.5 Visual — `FastGen` (`rooflineos.visual.v1`)
1. **Why this is a problem:** Creating sharp images and multi-second video breaks the picture into tens of thousands of tiny visual pieces (tokens). Standard comparison checks every piece against every other piece, so storage and math grow with the square of the piece count (`N^2`), overflowing desktop chip storage such as `{rtx5090['id']}` (`32 GB`).
2. **Why it is hard:** Simply shrinking the picture or dropping video frames blurs sharp edges and makes objects flicker across frames. Cutting comparison work must keep crisp detail and smooth frame-to-frame motion.
3. **What physically changes and why it works:**
   - Pack each image grid `32x` or `64x` smaller in width and height instead of `8x` before running the image generator (DC-AE deep-compression autoencoder). Moving from `8x` to `32x` cuts visual pieces per frame by `16x` and cuts all-pairs comparisons by `256x`.
   - Replace expensive all-pairs probability weighting (Softmax attention) with a linear-time pass `O(N*d)` (SANA) for still images, or a sparse distance-fading pass `O(N log N)` that checks nearby pieces densely and faraway pieces lightly (Radial Attention) for long video, removing the `N^2` storage blowup.
   - Build each image from a rough grid to a sharp grid across 10 size steps (VAR/HART next-scale prediction) and pack generator weights into 4 bits with a tiny 16-bit side list for rare spikes (SVDQuant W4A4) so the whole pipeline fits inside `32 GB` of chip storage.
4. **Which fundamental limit it hits (`waiting_or_movement`):** All-pairs comparison tables force the chip to write and read gigabytes of temporary scores across memory wires on every image-refining step.
5. **What test proves it wrong:** Run matched baseline and candidate visual pipelines on a pinned prompt and video-clip set on a named chip, followed by blind human visual grading where reviewers do not know which system made which output. If motion stability or blind human grades drop outside tolerance, reject the speedup.

---

## 3. Fail-Closed Preflight Gate & Governed Canary Rollback

RooflineOS separates **math planning** from **live production changes** using two fail-closed backend engines (fail-closed means any missing safety check blocks the change automatically):

1. **Production Acceptance Preflight (`platform/backend/app/services/production_preflight.py`):**
   - Checks **5 shared safety controls** (a real login identity server with local test logins turned off [IdP/JWKS], tamper-proof cryptographic report signing keys, encrypted browser sessions [HTTPS] with a `>=32`-character anti-forgery secret [CSRF], an independent human reviewer separate from the operator, and an auditable stop/undo rule) plus **2 family-specific controls** (7 checks per family).
   - Any missing control blocks release and returns `overall_status: "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"` with a deterministic digital fingerprint (`receipt_sha256`).
   - Hardcoded honesty rule: `claims_allowed: false` and `execution_authorized: false`.
2. **Governed Canary Rollout & Auto-Rollback (`platform/backend/app/services/router_fleet.py`):**
   - Step 1 (**Snapshot**): Reads current settings (`/admin/status`) and live timing counters (`/metrics`) from an approved server address (`ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS`). Stops before making any change (`aborted_before_apply`) if the router cannot be reached.
   - Step 2 (**Apply**): Sends the candidate serving cutoffs (`0 <= b_on < b_off`, `prefix_chars`).
   - Step 3 (**Canary Probe**): Re-reads `/admin/status` and `/metrics` to confirm the exact cutoffs took effect and check that average reply time stays below the ceiling (`roofline_request_latency_ms_sum / count <= kill_max_avg_latency_ms`).
   - Step 4 (**Auto-Rollback**): On any read error, cutoff mismatch, or reply-time breach, immediately restores `rollback_snapshot` and logs `outcome: "auto_rolled_back"` with a SHA-256 digital fingerprint and `claims_allowed: false`.

---

## 4. Cross-Plane Wire Architecture (`?handoff_b64=` & `?drift_b64=`)

RooflineOS operates as the **Hardware Execution & Physics Plane** paired with **Frontier Signal Atlas** (the Research & Triangulation Plane) over two stateless, auditable web-address contracts:

```text
  [Frontier Signal Atlas]  ──  /?handoff_b64=<base64url(MissionSpec)>  ──>  [RooflineOS Floor]
   (/floor or /studio)         • SHA-256 pinned source trend                 • Decodes in MissionHandoffBanner
                               • Fundamental limit + disproof test           • Compiles bounded family plan
                               • claims_allowed: false                       • Runs fail-closed preflight gate

  [RooflineOS Audit/Canary] ── /blind?drift_b64=<base64url(DriftProposal)> ─> [Frontier Signal Atlas]
   (auditHelpers.ts)           • Receipt SHA-256 + observed breach           • Queued for blind curator review
                               • Never auto-promotes claims                  • claims_allowed: false
```

- **Inbound (`?handoff_b64=`):** Carries a web-safe encoded text packet (`Base64URL JSON` `MissionSpec`) pinned to a validated trend's digital fingerprint (`source_sha256`). RooflineOS maps the trend via `frontier_bridge.py` to one of the 5 hardware families without authorizing live execution.
- **Outbound (`?drift_b64=`):** Sent by `auditHelpers.ts` when a receipt or live canary check exposes a gap between a published trend claim and chip physics. `claims_allowed` stays fixed at `false` in both directions.

---

## 5. What This Whitepaper Does Not Show (`claims_allowed: false`)

This document is an **implementation and physics-contract brief**, not a production speed report. It **does not show**:

- Measured word speed, reply delay, energy use, or word-prediction error on live NVIDIA H100, B200, RTX 5090, Jetson Thor, Apple M4 Max, or ARM Cortex-M7 chips.
- Shrunk 4-bit model compilation, real held-out task scores on full-precision model files, or blind human visual grades.
- Authenticated production deployment, customer fleet logs, or human Meaning Review sign-off.

### Three External `HOLD` Gates (0/5 Families Cleared)

| External Gate | Status | What Remains Blocked |
|---|---|---|
| **Gate 1 — Named Target Hardware & Real Workloads** | `HOLD` | No live AI chip (`/dev/nvidia0`), sensor serial board (`/dev/ttyUSB*`/`/dev/ttyACM*`), visual runtime, or multi-server cluster is attached in this sandbox. All physics solvers run deterministic math or synthetic-number models only. |
| **Gate 2 — Production Identity, Signing & Governance** | `HOLD` | No external production login server (IdP/JWKS), governed cryptographic report signing keys, or encrypted anti-forgery secret (HTTPS CSRF) is provisioned. Local test logins cannot clear production preflight. |
| **Gate 3 — Independent Human Meaning Review & Blind Evaluation** | `HOLD` | No independent human reviewer (separate from the operator) has completed Meaning Review, blind visual review, or robotics safety sign-off. Until all three gates clear, `claims_allowed: false` and `execution_authorized: false` remain enforced. |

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
- **Core Idea:** Measure every AI workload against real chip wires, hard storage walls, and automatic undo gates.

<!--
Speaker Notes:
Start by stating the honesty boundary clearly. This deck presents deterministic chip-physics math models, five hardware family planners, and fail-closed safety checklists. No fabricated chip speed numbers are shown, and `claims_allowed: false` stays locked until external hardware and independent human review gates clear.
-->""",
        # Slide 2
        f"""# The Memory Wall: Real Wires vs. Real Calculators

- An AI program stores billions of fixed numbers (weights) and multiplies them with your text or image to pick the next word or pixel.
- Inside an AI chip, a **large storage area** holds those billions of numbers, a **fast calculator** multiplies them, and **wires** connect the two.
- To write just **one** new word, the chip carries all those billions of numbers over the wires to the calculator, multiplies them once, and picks one word — then carries them all over again for the next word.
- On `{h100['id']}`, the calculator multiplies numbers **{h100['ridge_flops_per_byte']}** times faster than the wires carry each byte (`{h100['peak_fp16_tflops']}` TFLOP/s vs `{h100['hbm_bw_tb_s']}` TB/s). Writing one word at a time uses only **{h100['b1_util_pct']}%** of calculator speed and leaves it empty **{h100_idle_pct}%** of the time.
- **What flips the limit:** Grouping many users or checking several guessed words in one pass reuses the carried numbers, pushing math per byte past the balance point (**ridge point**).

<!--
Speaker Notes:
Explain the physical chip from zero background with zero metaphors. Model numbers sit in the chip's large storage area (HBM), while multiplication happens in the fast calculator (tensor cores). Writing one word at a time forces the chip to carry billions of numbers over the wires for tiny math, leaving the calculator empty 99.66% of the time on H100 until batching crosses the balance point.
-->""",
        # Slide 3
        f"""# 2.5D Roofline Diagram Spec & Pinned Catalog

```text
  Achieved Speed (Trillions of Math Ops / Second, log)
    ^
    |  B200 Roof ({b200['peak_fp16_tflops']} TF)         ______________________  <- Calculator-Bound
    |                           /  Balance = {b200['ridge_flops_per_byte']} ops/byte
    |  H100 Roof ({h100['peak_fp16_tflops']} TF)      /   ______________________
    |                       /   /  Balance = {h100['ridge_flops_per_byte']} ops/byte
    |  Wire-Speed-Bound    /   /
    |  Slope = Wire BW    /   /   [1-User Word Write sits left of balance]
    |  (3.35 - 8.0 TB/s) /   /    [Prompt Read & Many-User sit right]
    +--------------------------------------------------------------->
                          Math Operations per Byte Carried (FLOPs / Byte, log)
```

- **Catalog targets:** `{h100['id']}`, `{b200['id']}`, `{rtx5090['id']}`, `{m4['id']}`, `{thor['id']}`, `{m7['id']}`.
- **2.5D depth layer:** Tracks hard chip storage size (`GB` or `KB`) and chip-to-chip cable speed (`GB/s`) to show when storage size or cables cap speed before calculators do.

<!--
Speaker Notes:
Walk through the 2.5D roofline diagram spec in plain words. The horizontal axis is math operations done per byte carried over wires, the vertical axis is achieved calculator speed, and the depth layer tracks hard storage walls (such as 80 GB on H100 or 256 KB on Cortex-M7) and cross-chip cable speed. Every number comes straight from `platform/backend/app/config.py`.
-->""",
        # Slide 4
        f"""# Family 1 · `ElasticServe` (Serving)

- **Contract:** `rooflineos.serving.v1`
- **Problem & why it is hard:** Each chat saves short-term notes of earlier words. Reserving one giant fixed space per user wastes storage, long documents freeze live replies, and busy traffic fills calculators that sit empty in quiet hours.
- **Physical change:** Break saved chat notes into small 16-word pieces so unused space is shared (block-paged KV), trim old words for readers that only look nearby (DuoAttention), split document reading and word writing onto separate chips (PD disaggregation), and turn extra word guessing off once users reach the cutoff (`b_spec_off={h100['b_spec_off']}` H100 / `{b200['b_spec_off']}` B200, hysteresis-gated speculative decoding).
- **Limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Compare always-on guessing vs cutoff-gated guessing below and above `b_spec_off` on a pinned live-traffic trace.

<!--
Speaker Notes:
Explain why static word guessing breaks under daily traffic swings. Below `b_spec_off`, checking extra guessed words uses empty calculator time while waiting on memory wires. At or above `b_spec_off`, calculators are already full, so checking rejected guesses delays every active user.
-->""",
        # Slide 5
        f"""# Family 2 · `BitSmith` (Quantization)

- **Contract:** `rooflineos.precision.v1`
- **Problem & why it is hard:** Storing each number with 4 binary digits instead of 16 cuts bytes carried over wires by 4x, but rare 50x spikes in flowing numbers stretch one shared 4-bit range and crush normal numbers to zero.
- **Physical change:** Divide flowing spikes down and scale stored numbers up before rounding (SmoothQuant), protect the most important 1% of stored columns (AWQ W4A16), pull rare huge numbers into a tiny separate 16-bit list (SVDQuant W4A4), scale every 16 numbers separately (NVFP4 microscaling), and compare 2-out-of-4 zero patterns (`2:4`) against general zero-skipping tables (CSR).
- **Limit:** `information` & `waiting_or_movement`.
- **Disproof test:** Shrink a full-precision 16-bit model file (never pre-shrunk GGUF) on a named chip; reject if held-out task scores drop outside tolerance or bytes moved and per-word delay fail to shrink.

<!--
Speaker Notes:
State the BitSmith evidence boundary clearly. The local profiler measures synthetic rounding error only (`task_quality_evaluated: false`, `claims_allowed: false`). Real approval requires shrinking a full-precision 16-bit model on target silicon and checking held-out task scores.
-->""",
        # Slide 6
        f"""# Family 3 · `TinyForge` (Edge/MCU)

- **Contract:** `rooflineos.edge.v1`
- **Target envelope:** `{m7['name']}` (`256 KB` working memory / `1 MB` permanent storage) and `{thor['name']}`.
- **Problem & why it is hard:** Early photo-processing steps create temporary pixel grids larger than `256 KB` of working memory, and bare sensor chips have no backup disk so crossing `256 KB` causes an instant crash.
- **Physical change:** Process early photo steps in small `4x4` pixel squares instead of all at once (MCUNetV2 patching), overwrite finished color channels in place with pre-built instructions (TinyEngine AOT), and extract board-sized sub-networks from one parent network (OFA).
- **Limit:** `boundary_constraint` (hard working-memory crash wall).
- **Disproof test:** Run full-photo vs `4x4` square-scheduled binaries on a named sensor board or cycle-accurate simulator; fail if peak working memory exceeds `256 KB` or control-loop deadlines slip.

<!--
Speaker Notes:
Contrast big AI chip slowdowns with sensor chip hard walls. On a 256 KB Cortex-M7, crossing peak working memory does not slow the chip down; it crashes immediately. Processing small 4x4 pixel squares trades tiny border rework to keep temporary numbers inside 256 KB.
-->""",
        # Slide 7
        f"""# Family 4 · `ClusterCoPilot` (Cluster)

- **Contract:** `rooflineos.training.v1`
- **Problem & why it is hard:** Training stores model numbers, error signals, and update history (`16 * params_b` GB), overflowing one chip's storage. Network cables between server boxes (`50` GB/s) are 18x–36x slower than fast wires inside one server (`{h100['nvlink_gbps']}`–`{b200['nvlink_gbps']}` GB/s).
- **Physical change:** Keep frequent per-layer sum-and-share traffic inside one server's fast wires (Tensor Parallelism), push coarser stage handoffs and split-up training history across cross-server cables (Pipeline Parallelism + ZeRO-3/FSDP + Ring All-Reduce), and freeze 4-bit base numbers with tiny 16-bit add-on tables (QLoRA) for single-chip adaptation.
- **Limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Run bounded baseline vs candidate multi-server training jobs on a pinned dataset split; reject if step time, cable wait, learning error drop, or checkpoint recovery regresses.

<!--
Speaker Notes:
Highlight the physical cable speed ratio directly. Sending per-layer sum-and-share traffic over 50 GB/s cross-server cables leaves every calculator empty waiting on network packets. Keeping per-layer splits inside fast in-server wires and splitting training history fits per-chip storage without cross-server stalls.
-->""",
        # Slide 8
        f"""# Family 5 · `FastGen` (Visual)

- **Contract:** `rooflineos.visual.v1`
- **Problem & why it is hard:** Sharp images and video split into tens of thousands of visual pieces, so comparing every piece to every other piece (`N^2`) overflows `{rtx5090['id']}` (`32 GB`) storage and wire speed.
- **Physical change:** Pack image grids `32x`/`64x` smaller instead of `8x` (DC-AE, cutting pieces `16x` and `N^2` pairs `256x`), swap all-pairs weighting for linear `O(N*d)` passes (SANA) or sparse distance-fading `O(N log N)` video passes (Radial Attention), build images across 10 size steps (VAR/HART), and pack weights into 4 bits with a tiny 16-bit spike list (SVDQuant W4A4).
- **Limit:** `waiting_or_movement`.
- **Disproof test:** Run matched baseline vs candidate visual pipelines on a pinned prompt/clip set on a named chip with blind human visual grading; reject if motion stability or blind ratings drop outside tolerance.

<!--
Speaker Notes:
Stress that visual speedups without blind human visual checks are invalid. FastGen's acceptance contract requires a pinned clip set, a blind visual grading rubric, and logged reviewer disagreement before any quality claim is allowed.
-->""",
        # Slide 9
        f"""# Fail-Closed Preflight, Canary Rollback & Cross-Plane Wire

- **Preflight Gate (`production_preflight.py`):** 5 shared safety controls (real login server, cryptographic signing, encrypted anti-forgery sessions, independent human reviewer, logged undo rule) + 2 family controls (7 checks). Any missing control outputs `BLOCKED_FOR_PRODUCTION_ACCEPTANCE` with `claims_allowed: false`.
- **Governed Canary (`router_fleet.py`):** Save current settings -> apply candidate cutoffs -> check `/admin/status` + `/metrics` reply time -> automatic restore on any breach.
- **Cross-Plane Contracts:**
  - Atlas -> RooflineOS: `/?handoff_b64=<MissionSpec>` (SHA-256 source pinned)
  - RooflineOS -> Atlas: `/blind?drift_b64=<DriftProposal>` (blind curator review)

<!--
Speaker Notes:
Explain how the two repositories close the loop safely. Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends observed drift proposals back to Atlas via `?drift_b64=`. Neither side can auto-promote claims.
-->""",
        # Slide 10
        f"""# What This Deck Does Not Show (`claims_allowed: false`)

This deck presents **deterministic chip-physics math models and safety-gate contracts**—not measured live hardware speed reports.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live AI chip, sensor serial board, visual runtime, or multi-server cluster is attached in this local sandbox.
2. **`HOLD` Gate 2 — Production Login & Signing:** No production login server (IdP/JWKS), governed cryptographic signing keys, or encrypted anti-forgery secret (HTTPS CSRF) is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind visual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing engineering discipline. RooflineOS makes memory wire limits, storage walls, and automatic undo gates explicit, while refusing to claim live hardware speedups until external silicon, production credentials, and independent human reviewers close all three HOLD gates.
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
