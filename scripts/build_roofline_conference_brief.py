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

    return f"""# Fast AI Chips Wait On Memory Wires Until Real Hardware Checks Clear

**Document Status:** `review_status: "draft_awaiting_meaning_review"` · `claims_allowed: false` · `execution_authorized: false`
**Track:** RooflineOS Hardware-Systems & Co-Design Reference (MIT 6.5940)
**Governance Boundary:** Deterministic chip-physics math models and safety-gate contracts only. Zero measured live AI chip, sensor board, or server cluster speed claims.

---

## Carrying Billions of Stored Numbers Leaves Fast Chip Calculators Empty Most of the Time

**Section Scope:** The Memory Wall & Roofline Physics — deterministic single-chip math.

### Writing One Word at a Time Forces Full Memory Reads for Tiny Math
Why does a fast AI chip sit almost empty when writing an answer for one person, one word at a time?

### Moving All Stored Numbers Over Slow Wires Causes Nearly All Waiting Time
An AI program stores billions of fixed numbers (called weights). It multiplies those numbers with your text or image to pick the next word or pixel.

- Inside an AI chip, a **large storage area** holds those billions of numbers (`HBM`). A **fast calculator** multiplies them (`tensor cores`) beside a tiny fast scratchpad (`SRAM`). **Wires** connect the storage area to the calculator.
- Each stored number normally takes 16 binary digits, or 2 bytes (`FP16`). The wires between storage and the calculator carry only a fixed number of bytes each second.
- To write **one** new word, the chip carries all those billions of numbers over the wires, multiplies them once, and picks one word. For the next word, it carries all of them over the wires again.
- On `{h100['id']}`, the calculator multiplies numbers **{h100['ridge_flops_per_byte']}** times faster than the wires carry each byte. Writing one word for one person uses **{h100['b1_util_pct']}%** of top speed and leaves the calculator empty **{h100_idle_pct}%** of the time.

### Grouping Many Readers Together Reuses Loaded Numbers Until Calculators Fill Up
When a chip writes words for many people at once, it carries the stored numbers over the wires once and reuses them. Checking several guessed words in one pass does the same reuse. Once math per carried byte crosses the chip's balance point (`ridge point`), the speed limit flips from wire speed to calculator speed.

### Single-Chip Wire Math Still Leaves Out Caches, Cables, and Heat Limits
Real chips include several small on-chip temporary storage layers (`caches`) and limits on how fast instructions start. Different number sizes also run at different math speeds. Single-chip wire math leaves out slower cables linking separate chips and heat limits on small battery-powered boards.

### Six Real Chip Specs Show Where Wire Speed and Storage Walls Strike
All numbers below come directly from `HARDWARE_CATALOG` in `platform/backend/app/config.py`. Single-user speed shares come from `compute_roofline(batch_tokens=1, hidden_dim=4096, bytes_per_elem=2)`. They are catalog specs and math models, not measured silicon benchmarks.

How to read each column:
- **Peak FP16 (TFLOP/s):** Top calculator speed in trillions of 16-bit math operations per second.
- **Memory BW (TB/s):** Wire carrying speed in trillions of bytes moved per second from storage to calculator.
- **Ridge Point (FLOP/B):** Math operations needed per carried byte before the calculator stops waiting on wires.
- **Memory (GB):** Total chip storage size in billions of bytes (`0.00025` GB equals `256` KB on a sensor chip).
- **NVLink (GB/s):** Speed of fast cables linking chips inside one server (`0.0` means a standalone chip).
- **`b_spec_off`:** Active user count where extra word guessing turns off because the calculator is full.
- **B=1 Util (%):** Share of top calculator speed used when writing one word for one person (`batch_tokens=1`).

{hw_table}

What these catalog numbers show directly:
- On `{h100['id']}`, writing one 16-bit word uses **{h100['b1_util_pct']}%** of top calculator speed. The chip needs **{h100['ridge_flops_per_byte']} math operations per byte** carried to keep its calculator busy.
- On `{b200['id']}`, top calculator speed (`{b200['peak_fp16_tflops']}` TFLOP/s) and wire speed (`{b200['hbm_bw_tb_s']}` TB/s) rise together. Its balance point sits at **{b200['ridge_flops_per_byte']} math operations per byte**.
- On `{thor['id']}`, wire speed (`{thor['hbm_bw_tb_s']}` TB/s) is much smaller relative to calculator speed (`{thor['peak_fp16_tflops']}` TFLOP/s). Its balance point rises to **{thor['ridge_flops_per_byte']} math operations per byte**.
- On `{m7['id']}`, total chip storage (`256 KB` working memory and `1 MB` permanent storage) is the hard wall long before calculator speed matters.

---

## Five Hardware Workloads Trace Every Slowdown Back to Six Physical Limits

Every RooflineOS hardware family traces its design down to one of six hard physical or system limits. Those six limits are `information` (rounding away real signal), `waiting_or_movement` (carrying bytes over wires), and `feedback_or_delay` (traffic queues). The remaining three are `sample_support` (too few test examples), `boundary_constraint` (hard storage walls), and `incentive_or_proxy_gap` (optimizing an easy proxy score).

### Splitting Saved Chat Notes and Gating Word Guesses Stops Live Chat Pauses
**Family & Contract:** `ElasticServe` (`rooflineos.serving.v1`)

1. **Why this is a problem:** Running live chats for many users wastes chip storage and causes sudden pauses. Each chat saves short-term notes of earlier words so the program avoids re-reading the whole chat. Reserving one giant fixed space per user leaves large empty gaps in chip storage. Mixing long incoming documents with single-word replies freezes active chats until reading finishes.
2. **Why it is hard:** Live traffic changes every minute. When few people chat, the calculator sits empty waiting for stored numbers over the wires. When many people chat, the calculator fills up completely. Any fixed rule that speeds up quiet hours overloads the calculator during busy hours.
3. **What physically changes and why it works:**
   - Break each chat's saved short-term notes of earlier words into fixed 16-word pieces (`block_size=16`). Unused pieces are shared across users instead of sitting empty inside reserved spaces (`paged KV`).
   - Keep full saved word history only for internal look-back readers that search far back in a chat (`DuoAttention`). Trim older words for readers that check only recent words, cutting bytes carried per new word.
   - Run heavy full-document reading and single-word reply writing on separate groups of chips (`PD disaggregation`). Long incoming prompts then stop freezing active users.
   - Let a tiny helper guess upcoming words only while active users stay below the chip's cutoff (`b_spec_off={h100['b_spec_off']}` on H100 and `{b200['b_spec_off']}` on B200). Turn guessing off at that cutoff and require traffic to drop lower before restarting (`0 <= b_on < b_off`). Checking wrong guesses then stops delaying real users when calculators are full.
4. **Which fundamental limit it hits (`waiting_or_movement` and `feedback_or_delay`):** Quiet-hour serving stalls waiting for bytes on memory wires. Busy-hour guessing queues behind full calculators and raises reply delay.
5. **What test proves it wrong:** Run a pinned live-traffic trace on a named AI chip comparing always-on guessing against cutoff-gated guessing. Test both below `b_spec_off` and at or above `b_spec_off`. If always-on guessing wins at or above `b_spec_off` within reply-time limits, the cutoff boundary is wrong.

### Packing Numbers Into Four Bits Cuts Wire Traffic When Rare Spikes Stay Isolated
**Family & Contract:** `BitSmith` (`rooflineos.precision.v1`)

1. **Why this is a problem:** Carrying billions of 16-bit stored numbers over wires for every written word clogs the wires. Storing each number with 4 binary digits instead of 16 cuts bytes carried by 4x. That directly cuts wire waiting time.
2. **Why it is hard:** A tiny share of live numbers flowing through the program jump 50x larger than normal numbers. Stretching one shared 4-bit range across both normal numbers and rare spikes rounds normal numbers down to zero. That ruins the program's answers.
3. **What physically changes and why it works:**
   - Divide the largest live flowing numbers down before rounding and multiply matching stored numbers up (`s_j = |x_j|^alpha / |w_j|^(1-alpha)`). That shrinks the worst spikes before converting to 4-bit or 8-bit storage (`SmoothQuant`).
   - Find the most important 1% of stored number columns and scale them up before 4-bit rounding (`AWQ W4A16`). Key values keep fine spacing while 99% of stored numbers shrink to 4 bits.
   - Pull rare huge numbers into a tiny separate 16-bit list of 16 paired columns (`SVDQuant W4A4`). Normal 4-bit stored and flowing numbers then round cleanly without spike distortion.
   - Give every 16 numbers their own 8-bit scale factor so one huge number affects only 15 neighbors (`NVFP4`). Compare chip-friendly 2-out-of-4 zero patterns (`2:4`) against general zero-skipping tables (`CSR`) that add address-lookup overhead.
4. **Which fundamental limit it hits (`information` and `waiting_or_movement`):** Fewer binary digits per number move fewer bytes over wires. However, rounding throws away real signal whenever rare spikes dominate the number grid.
5. **What test proves it wrong:** Start from a full-precision 16-bit model file (`FP16`/`BF16`, never pre-shrunk `GGUF`) and shrink it on a named chip. Reject the format if held-out test scores drop outside tolerance. Also reject it if bytes moved and per-word delay fail to shrink versus 16-bit.

### Processing Tiny Four-by-Four Photo Squares Stops Sensor Chips From Crashing Out of Memory
**Family & Contract:** `TinyForge` (`rooflineos.edge.v1`)

1. **Why this is a problem:** Tiny sensor chips inside cameras, wearables, and small robots have almost no working memory. `{m7['id']}` has only `256 KB` of working memory (`SRAM`) and `1 MB` of permanent storage (`flash`). Even when stored numbers fit inside `1 MB`, early photo steps create temporary pixel grids larger than `256 KB`.
2. **Why it is hard:** A bare sensor chip has no backup disk to spill extra data onto. Crossing `256 KB` of working memory by even one byte crashes the program immediately instead of slowing it down.
3. **What physically changes and why it works:**
   - Process the first heavy photo steps in small `4x4` pixel squares instead of the whole photo at once (`MCUNetV2`). Temporary numbers then stay small enough to fit inside `256 KB` of working memory.
   - Build fixed machine instructions ahead of time that overwrite finished color channels in place (`TinyEngine`). That removes extra temporary copies during single-channel image filters.
   - Train one shared parent network and extract smaller sub-networks sized to each board's exact memory and timing budget (`Once-for-All`). One recipe covers tiny `{m7['id']}` sensors up to `{thor['id']}` robotics boards.
4. **Which fundamental limit it hits (`boundary_constraint`):** Hard physical working memory capacity is a strict wall. Crossing `256 KB` causes an immediate out-of-memory crash on bare sensor silicon.
5. **What test proves it wrong:** Run full-photo binaries against `4x4` square-scheduled binaries on a named sensor board or cycle-accurate simulator. Use a pinned camera workload. If peak working memory exceeds `256 KB` or frame timing misses the control-loop deadline, the build fails.

### Keeping Heavy Per-Layer Sharing Inside One Server Prevents Slow Network Cable Stalls
**Family & Contract:** `ClusterCoPilot` (`rooflineos.training.v1`)

1. **Why this is a problem:** Teaching a large AI model does not fit on one chip. Training must hold stored model numbers, error signals (`gradients`), and running update history (`optimizer states`). Holding all three takes roughly `16 * params_b` GB, overflowing `80 GB` or `192 GB` on one chip. Splitting training across servers adds heavy cable traffic.
2. **Why it is hard:** Short wires inside one server (`NVLink`: `{h100['nvlink_gbps']}` GB/s on H100 and `{b200['nvlink_gbps']}` GB/s on B200) carry 18x to 36x more bytes per second than cables between servers (`50` GB/s). Summing results after every layer over `50` GB/s cross-server cables leaves every calculator empty waiting on network packets.
3. **What physically changes and why it works:**
   - Keep frequent per-layer splitting strictly inside one server box's fast chip-to-chip wires (`Tensor Parallelism`). Heavy sum-and-share steps (`all-reduce`) then never touch slow cross-server cables.
   - Send coarser stage handoffs and split-up training history across slower `50` GB/s cross-server cables (`Pipeline Parallelism`, `ZeRO-3`/`FSDP`). Pass error chunks around a closed loop of chips (`Ring All-Reduce`) so cables stay busy without central bottlenecks.
   - For single-chip adaptation, freeze base numbers in compact 4-bit storage and train tiny 16-bit add-on tables (`QLoRA`). Total training storage then fits inside one chip.
4. **Which fundamental limit it hits (`waiting_or_movement` and `boundary_constraint`):** Full training history overflows one chip's storage wall. Sending frequent per-layer sync traffic over slow cross-server cables leaves calculators empty waiting for network bytes.
5. **What test proves it wrong:** Run bounded baseline and candidate training jobs on a named multi-server cluster with a pinned dataset split. Reject the placement plan if step time, cable wait, learning error drop, or checkpoint restart recovery gets worse.

### Shrinking Visual Grids Early Cuts All-Pairs Comparison Work to Fit Desktop Chips
**Family & Contract:** `FastGen` (`rooflineos.visual.v1`)

1. **Why this is a problem:** Creating sharp images and multi-second video splits the picture into tens of thousands of visual pieces (`tokens`). Standard comparison checks every piece against every other piece (`N^2`). Storage and math then grow with the square of piece count, overflowing `{rtx5090['id']}` (`32 GB`).
2. **Why it is hard:** Simply shrinking the picture or dropping video frames blurs sharp edges and makes objects flicker. Cutting comparison work must still keep crisp detail and smooth motion across frames.
3. **What physically changes and why it works:**
   - Pack each image grid `32x` or `64x` smaller in width and height instead of `8x` before generation (`DC-AE`). Moving from `8x` to `32x` cuts visual pieces by `16x` and cuts all-pairs comparisons by `256x`.
   - Replace all-pairs comparison with a linear-time pass `O(N*d)` for still images (`SANA`) or a distance-fading pass `O(N log N)` for long video (`Radial Attention`). Nearby pieces check densely while faraway pieces check lightly, removing the `N^2` storage blowup.
   - Build each image from a rough grid to a sharp grid across 10 size steps (`VAR`/`HART`). Pack generator numbers into 4 bits with a tiny 16-bit spike list (`SVDQuant W4A4`) so everything fits inside `32 GB`.
4. **Which fundamental limit it hits (`waiting_or_movement`):** All-pairs comparison tables force the chip to write and read gigabytes of temporary scores across memory wires on every image-refining step.
5. **What test proves it wrong:** Run matched baseline and candidate visual pipelines on a pinned prompt and video-clip set on a named chip. Follow with blind human visual grading where reviewers do not know which system made each output. Reject the speedup if motion stability or blind ratings drop outside tolerance.

---

## Missing Safety Checks Block Live Changes and Bad Reply Times Trigger Automatic Rollback

**Section Scope:** Fail-Closed Preflight Gate & Governed Canary Rollback.

RooflineOS separates **math planning** from **live production changes** using two fail-closed backend engines. Fail-closed means any missing safety check blocks the change automatically.

1. **Production Acceptance Preflight (`platform/backend/app/services/production_preflight.py`):**
   - Checks **5 shared safety controls** plus **2 family-specific controls** (7 checks per family). The shared controls require a real login server with test logins off (`IdP`/`JWKS`), cryptographic signing keys, and encrypted sessions (`HTTPS`) with a `>=32`-character secret (`CSRF`). They also require an independent human reviewer and an auditable undo rule.
   - Any missing control blocks release and returns `overall_status: "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"` with a deterministic digital fingerprint (`receipt_sha256`).
   - Hardcoded honesty rule: `claims_allowed: false` and `execution_authorized: false`.
2. **Governed Canary Rollout & Auto-Rollback (`platform/backend/app/services/router_fleet.py`):**
   - Step 1 (**Snapshot**): Reads current settings (`/admin/status`) and live timing counters (`/metrics`) from an approved address (`ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS`). Stops before any change (`aborted_before_apply`) if the router is unreachable.
   - Step 2 (**Apply**): Sends the candidate serving cutoffs (`0 <= b_on < b_off`, `prefix_chars`).
   - Step 3 (**Canary Probe**): Re-reads `/admin/status` and `/metrics` to confirm the exact cutoffs took effect. Checks that average reply time stays below the ceiling (`roofline_request_latency_ms_sum / count <= kill_max_avg_latency_ms`).
   - Step 4 (**Auto-Rollback**): On any read error, cutoff mismatch, or reply-time breach, restores `rollback_snapshot` immediately. Logs `outcome: "auto_rolled_back"` with a SHA-256 fingerprint and `claims_allowed: false`.

---

## Two Auditable Web Links Carry Research Claims In and Observed Hardware Gaps Back

RooflineOS operates as the **Hardware Execution & Physics Plane** paired with **Frontier Signal Atlas** over two stateless, auditable web-address contracts.

```text
  [Frontier Signal Atlas]  ──  /?handoff_b64=<base64url(MissionSpec)>  ──>  [RooflineOS Floor]
   (/floor or /studio)         • SHA-256 pinned source trend                 • Decodes in MissionHandoffBanner
                               • Fundamental limit + disproof test           • Compiles bounded family plan
                               • claims_allowed: false                       • Runs fail-closed preflight gate

  [RooflineOS Audit/Canary] ── /blind?drift_b64=<base64url(DriftProposal)> ─> [Frontier Signal Atlas]
   (auditHelpers.ts)           • Receipt SHA-256 + observed breach           • Queued for blind curator review
                               • Never auto-promotes claims                  • claims_allowed: false
```

- **Inbound (`?handoff_b64=`):** Carries a web-safe encoded text packet (`Base64URL JSON` `MissionSpec`) pinned to a trend's digital fingerprint (`source_sha256`). `frontier_bridge.py` maps the trend to one of the 5 hardware families without authorizing live execution.
- **Outbound (`?drift_b64=`):** Sent by `auditHelpers.ts` when a receipt or live check exposes a gap between a published claim and chip physics. `claims_allowed` stays fixed at `false` in both directions.

---

## Deterministic Chip Math Proves Nothing About Live Silicon Speed Until External Gates Clear

**What This Whitepaper Does Not Show (`claims_allowed: false`):** This document is an **implementation and physics-contract brief**, not a production speed report. It **does not show**:

- Measured word speed, reply delay, energy use, or word-prediction error on live NVIDIA H100, B200, RTX 5090, Jetson Thor, Apple M4 Max, or ARM Cortex-M7 chips.
- Shrunk 4-bit model compilation, real held-out task scores on full-precision model files, or blind human visual grades.
- Authenticated production deployment, customer fleet logs, or human Meaning Review sign-off.

### Three Unmet External Gates Keep Live Speed Claims Locked Across All Five Families

**Status:** Three External `HOLD` Gates (0/5 Families Cleared).

| External Gate | Status | What Remains Blocked |
|---|---|---|
| **Gate 1 — Named Target Hardware & Real Workloads** | `HOLD` | No live AI chip (`/dev/nvidia0`), sensor serial board (`/dev/ttyUSB*`/`/dev/ttyACM*`), visual runtime, or multi-server cluster is attached here. All solvers run deterministic math or synthetic models only. |
| **Gate 2 — Production Identity, Signing & Governance** | `HOLD` | No external login server (`IdP`/`JWKS`), governed signing keys, or encrypted anti-forgery secret (`HTTPS CSRF`) is provisioned. Local test logins cannot clear production preflight. |
| **Gate 3 — Independent Human Meaning Review & Blind Evaluation** | `HOLD` | No independent human reviewer has completed Meaning Review, blind visual review, or robotics safety sign-off. Until all three gates clear, `claims_allowed: false` and `execution_authorized: false` remain enforced. |

---

## Ten Inspected Source Files Pin Every Spec and Rule With Digital Fingerprints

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
        f"""# Fast AI Chips Wait On Memory Wires Until Real Hardware Checks Clear
### Chip Wire Limits, Hard Storage Walls, and Automatic Undo Gates Explained Simply

- **Status:** `review_status: "draft_awaiting_meaning_review"`
- **Governance:** `claims_allowed: false` · `execution_authorized: false`
- **Core Idea:** Measure every AI workload against real chip wires, hard storage walls, and automatic undo gates.

<!--
Speaker Notes:
Start by stating the honesty boundary clearly. This deck presents deterministic chip-physics math models, five hardware family planners, and fail-closed safety checklists. No fabricated chip speed numbers are shown. `claims_allowed: false` stays locked until external hardware and independent human review gates clear.
-->""",
        # Slide 2
        f"""# Writing One Word at a Time Leaves Fast Chip Calculators Empty Most Seconds

- An AI program stores billions of fixed numbers (weights). It multiplies them with your text or image to pick the next word or pixel.
- Inside an AI chip, a **large storage area** holds those billions of numbers, a **fast calculator** multiplies them, and **wires** connect the two.
- To write **one** new word, the chip carries all those billions of numbers over the wires, multiplies them once, and picks one word. Then it carries them all over again.
- On `{h100['id']}`, the calculator multiplies numbers **{h100['ridge_flops_per_byte']}** times faster than wires carry each byte (`{h100['peak_fp16_tflops']}` TFLOP/s vs `{h100['hbm_bw_tb_s']}` TB/s). Single-word writing uses **{h100['b1_util_pct']}%** of calculator speed and leaves it empty **{h100_idle_pct}%** of the time.
- **What flips the limit:** Grouping many users or checking guessed words in one pass reuses carried numbers past the balance point (`ridge point`).

<!--
Speaker Notes:
Explain the physical chip from zero background with zero metaphors. Model numbers sit in the chip's large storage area (`HBM`), while multiplication happens in the fast calculator (`tensor cores`). Writing one word at a time leaves the calculator empty 99.66% of the time on H100 until batching crosses the balance point.
-->""",
        # Slide 3
        f"""# Six Real Chip Specs Pin Where Wire Speed and Storage Walls Strike

**Diagram Spec:** 2.5D Roofline Diagram Spec & Pinned Hardware Catalog.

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
- **Depth layer:** Tracks hard chip storage (`GB` or `KB`) and chip-to-chip cable speed (`GB/s`) to show when storage or cables cap speed first.

<!--
Speaker Notes:
Walk through the 2.5D roofline diagram spec in plain words. The horizontal axis is math operations done per byte carried over wires. The vertical axis is achieved calculator speed. The depth layer tracks hard storage walls (`80 GB` on H100, `256 KB` on Cortex-M7) and cross-chip cable speed from `platform/backend/app/config.py`.
-->""",
        # Slide 4
        f"""# Splitting Saved Chat Notes and Gating Word Guesses Stops Live Chat Pauses

- **Family & Contract:** `ElasticServe` (`rooflineos.serving.v1`)
- **Problem & why it is hard:** Each chat saves short-term notes of earlier words. Reserving one giant fixed space per user wastes storage, long documents freeze live replies, and busy traffic fills calculators that sit empty in quiet hours.
- **Physical change:** Split saved chat notes into 16-word pieces (`paged KV`) and trim old words for nearby-only readers (`DuoAttention`). Separate document reading from word writing (`PD disaggregation`), and stop word guessing at the user cutoff (`b_spec_off={h100['b_spec_off']}` H100 / `{b200['b_spec_off']}` B200).
- **Limit:** `waiting_or_movement` & `feedback_or_delay`.
- **Disproof test:** Compare always-on guessing vs cutoff-gated guessing below and above `b_spec_off` on a pinned live-traffic trace.

<!--
Speaker Notes:
Explain why static word guessing breaks under daily traffic swings. Below `b_spec_off`, checking extra guessed words uses empty calculator time while waiting on memory wires. At or above `b_spec_off`, calculators are already full, so checking rejected guesses delays every active user.
-->""",
        # Slide 5
        f"""# Packing Numbers Into Four Bits Cuts Wire Traffic When Rare Spikes Stay Isolated

- **Family & Contract:** `BitSmith` (`rooflineos.precision.v1`)
- **Problem & why it is hard:** Storing each number with 4 binary digits instead of 16 cuts bytes carried over wires by 4x. However, rare 50x spikes in flowing numbers stretch one shared 4-bit range and crush normal numbers to zero.
- **Physical change:** Scale spikes down before rounding (`SmoothQuant`), protect the key 1% of stored columns (`AWQ W4A16`), and isolate rare huge numbers in a tiny 16-bit list (`SVDQuant W4A4`). Scale every 16 numbers separately (`NVFP4`), and compare `2:4` zero patterns against `CSR` lookup tables.
- **Limit:** `information` & `waiting_or_movement`.
- **Disproof test:** Shrink a full-precision 16-bit model file (never pre-shrunk `GGUF`) on a named chip. Reject if held-out task scores drop outside tolerance or bytes moved fail to shrink.

<!--
Speaker Notes:
State the BitSmith evidence boundary clearly. The local profiler measures synthetic rounding error only (`task_quality_evaluated: false`, `claims_allowed: false`). Real approval requires shrinking a full-precision 16-bit model on target silicon and checking held-out task scores.
-->""",
        # Slide 6
        f"""# Processing Tiny Four-by-Four Photo Squares Stops Sensor Chips From Crashing Out of Memory

- **Family & Contract:** `TinyForge` (`rooflineos.edge.v1`)
- **Target envelope:** `{m7['name']}` (`256 KB` working memory / `1 MB` permanent storage) and `{thor['name']}`.
- **Problem & why it is hard:** Early photo steps create temporary pixel grids larger than `256 KB` of working memory. Bare sensor chips have no backup disk, so crossing `256 KB` causes an instant crash.
- **Physical change:** Process early photo steps in small `4x4` pixel squares (`MCUNetV2`), overwrite finished color channels in place with pre-built instructions (`TinyEngine`), and extract board-sized sub-networks from one parent network (`OFA`).
- **Limit:** `boundary_constraint` (hard working-memory crash wall).
- **Disproof test:** Run full-photo vs `4x4` square-scheduled binaries on a named sensor board or cycle-accurate simulator. Fail if peak working memory exceeds `256 KB` or control-loop deadlines slip.

<!--
Speaker Notes:
Contrast big AI chip slowdowns with sensor chip hard walls. On a 256 KB Cortex-M7, crossing peak working memory does not slow the chip down; it crashes immediately. Processing small 4x4 pixel squares trades tiny border rework to keep temporary numbers inside 256 KB.
-->""",
        # Slide 7
        f"""# Keeping Heavy Per-Layer Sharing Inside One Server Prevents Slow Network Cable Stalls

- **Family & Contract:** `ClusterCoPilot` (`rooflineos.training.v1`)
- **Problem & why it is hard:** Training holds model numbers, error signals, and update history (`16 * params_b` GB), overflowing one chip. Cables between servers (`50` GB/s) are 18x–36x slower than wires inside one server (`{h100['nvlink_gbps']}`–`{b200['nvlink_gbps']}` GB/s).
- **Physical change:** Keep frequent per-layer sharing inside one server's fast wires (`Tensor Parallelism`). Push coarser stage handoffs and split-up history across cross-server cables (`Pipeline Parallelism`, `ZeRO-3`/`FSDP`, `Ring All-Reduce`), and use 4-bit base numbers with 16-bit add-on tables (`QLoRA`) on one chip.
- **Limit:** `waiting_or_movement` & `boundary_constraint`.
- **Disproof test:** Run bounded baseline vs candidate multi-server training jobs on a pinned dataset split. Reject if step time, cable wait, learning error drop, or checkpoint recovery regresses.

<!--
Speaker Notes:
Highlight the physical cable speed ratio directly. Sending per-layer sum-and-share traffic over 50 GB/s cross-server cables leaves every calculator empty waiting on network packets. Keeping per-layer splits inside fast in-server wires fits per-chip storage without cross-server stalls.
-->""",
        # Slide 8
        f"""# Shrinking Visual Grids Early Cuts All-Pairs Comparison Work to Fit Desktop Chips

- **Family & Contract:** `FastGen` (`rooflineos.visual.v1`)
- **Problem & why it is hard:** Sharp images and video split into tens of thousands of visual pieces. Comparing every piece to every other piece (`N^2`) overflows `{rtx5090['id']}` (`32 GB`) storage and wire speed.
- **Physical change:** Pack image grids `32x`/`64x` smaller instead of `8x` (`DC-AE`, cutting pieces `16x` and `N^2` pairs `256x`). Swap all-pairs comparison for linear `O(N*d)` (`SANA`) or sparse `O(N log N)` video passes (`Radial Attention`), build across 10 size steps (`VAR`/`HART`), and pack weights to 4 bits (`SVDQuant W4A4`).
- **Limit:** `waiting_or_movement`.
- **Disproof test:** Run matched baseline vs candidate visual pipelines on a pinned prompt and clip set on a named chip. Reject if motion stability or blind human visual grades drop outside tolerance.

<!--
Speaker Notes:
Stress that visual speedups without blind human visual checks are invalid. FastGen's acceptance contract requires a pinned clip set, a blind visual grading rubric, and logged reviewer disagreement before any quality claim is allowed.
-->""",
        # Slide 9
        f"""# Missing Safety Checks Block Live Changes and Bad Reply Times Trigger Automatic Rollback

- **Preflight Gate (`production_preflight.py`):** Checks 5 shared safety controls (real login server, cryptographic signing, encrypted anti-forgery sessions, independent human reviewer, logged undo rule) plus 2 family controls. Any missing control outputs `BLOCKED_FOR_PRODUCTION_ACCEPTANCE` with `claims_allowed: false`.
- **Governed Canary (`router_fleet.py`):** Save current settings -> apply candidate cutoffs -> check `/admin/status` + `/metrics` reply time -> automatic restore on any breach.
- **Cross-Plane Contracts:**
  - Atlas -> RooflineOS: `/?handoff_b64=<MissionSpec>` (SHA-256 source pinned).
  - RooflineOS -> Atlas: `/blind?drift_b64=<DriftProposal>` (blind curator review).

<!--
Speaker Notes:
Explain how the two repositories close the loop safely. Frontier Signal Atlas sends source-pinned MissionSpecs into RooflineOS via `?handoff_b64=`, and RooflineOS sends observed drift proposals back to Atlas via `?drift_b64=`. Neither side can auto-promote claims.
-->""",
        # Slide 10
        f"""# Three Unmet External Gates Keep Live Hardware Speed Claims Locked at Zero

**What This Deck Does Not Show (`claims_allowed: false`):** This deck presents deterministic chip-physics math models and safety-gate contracts, not measured live hardware speed reports.

**Three External `HOLD` Gates (0/5 Families Cleared):**
1. **`HOLD` Gate 1 — Named Target Hardware:** No live AI chip, sensor serial board, visual runtime, or multi-server cluster is attached in this local sandbox.
2. **`HOLD` Gate 2 — Production Login & Signing:** No production login server (`IdP`/`JWKS`), governed cryptographic signing keys, or encrypted anti-forgery secret (`HTTPS CSRF`) is provisioned.
3. **`HOLD` Gate 3 — Independent Human Review:** No independent reviewer has completed Meaning Review, blind visual review, or safety sign-off.

<!--
Speaker Notes:
Close by reinforcing engineering discipline. RooflineOS makes memory wire limits, storage walls, and automatic undo gates explicit. Live hardware speedups remain locked until external silicon, production credentials, and independent human reviewers close all three HOLD gates.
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
