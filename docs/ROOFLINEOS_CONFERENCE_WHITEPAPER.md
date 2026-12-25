# Fast AI Chips Wait On Memory Wires Until Real Hardware Checks Clear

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
- On `h100_sxm_80gb`, the calculator multiplies numbers **295.22** times faster than the wires carry each byte. Writing one word for one person uses **0.34%** of top speed and leaves the calculator empty **99.66%** of the time.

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

| Hardware ID | Target Name | Peak FP16 (TFLOP/s) | Memory BW (TB/s) | Ridge Point (FLOP/B) | Memory (GB) | NVLink (GB/s) | `b_spec_off` | B=1 Util (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `h100_sxm_80gb` | NVIDIA H100 SXM (80 GB) | 989.0 | 3.35 | 295.22 | 80.0 | 900.0 | 24 | 0.34% |
| `b200_192gb` | NVIDIA B200 (192 GB) | 2250.0 | 8.0 | 281.25 | 192.0 | 1800.0 | 28 | 0.36% |
| `rtx_5090_32gb` | NVIDIA RTX 5090 (32 GB) | 419.0 | 1.79 | 234.08 | 32.0 | 64.0 | 16 | 0.43% |
| `apple_m4_max_128gb` | Apple M4 Max Unified (128 GB) | 54.0 | 0.546 | 98.9 | 128.0 | 0.0 | 8 | 1.01% |
| `jetson_thor_128gb` | NVIDIA Jetson Thor (128 GB) | 250.0 | 0.273 | 915.75 | 128.0 | 0.0 | 12 | 0.11% |
| `cortex_m7_256kb` | ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash) | 0.0005 | 0.002 | 0.25 | 0.00025 | 0.0 | 1 | 100.0% |

What these catalog numbers show directly:
- On `h100_sxm_80gb`, writing one 16-bit word uses **0.34%** of top calculator speed. The chip needs **295.22 math operations per byte** carried to keep its calculator busy.
- On `b200_192gb`, top calculator speed (`2250.0` TFLOP/s) and wire speed (`8.0` TB/s) rise together. Its balance point sits at **281.25 math operations per byte**.
- On `jetson_thor_128gb`, wire speed (`0.273` TB/s) is much smaller relative to calculator speed (`250.0` TFLOP/s). Its balance point rises to **915.75 math operations per byte**.
- On `cortex_m7_256kb`, total chip storage (`256 KB` working memory and `1 MB` permanent storage) is the hard wall long before calculator speed matters.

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
   - Let a tiny helper guess upcoming words only while active users stay below the chip's cutoff (`b_spec_off=24` on H100 and `28` on B200). Turn guessing off at that cutoff and require traffic to drop lower before restarting (`0 <= b_on < b_off`). Checking wrong guesses then stops delaying real users when calculators are full.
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

1. **Why this is a problem:** Tiny sensor chips inside cameras, wearables, and small robots have almost no working memory. `cortex_m7_256kb` has only `256 KB` of working memory (`SRAM`) and `1 MB` of permanent storage (`flash`). Even when stored numbers fit inside `1 MB`, early photo steps create temporary pixel grids larger than `256 KB`.
2. **Why it is hard:** A bare sensor chip has no backup disk to spill extra data onto. Crossing `256 KB` of working memory by even one byte crashes the program immediately instead of slowing it down.
3. **What physically changes and why it works:**
   - Process the first heavy photo steps in small `4x4` pixel squares instead of the whole photo at once (`MCUNetV2`). Temporary numbers then stay small enough to fit inside `256 KB` of working memory.
   - Build fixed machine instructions ahead of time that overwrite finished color channels in place (`TinyEngine`). That removes extra temporary copies during single-channel image filters.
   - Train one shared parent network and extract smaller sub-networks sized to each board's exact memory and timing budget (`Once-for-All`). One recipe covers tiny `cortex_m7_256kb` sensors up to `jetson_thor_128gb` robotics boards.
4. **Which fundamental limit it hits (`boundary_constraint`):** Hard physical working memory capacity is a strict wall. Crossing `256 KB` causes an immediate out-of-memory crash on bare sensor silicon.
5. **What test proves it wrong:** Run full-photo binaries against `4x4` square-scheduled binaries on a named sensor board or cycle-accurate simulator. Use a pinned camera workload. If peak working memory exceeds `256 KB` or frame timing misses the control-loop deadline, the build fails.

### Keeping Heavy Per-Layer Sharing Inside One Server Prevents Slow Network Cable Stalls
**Family & Contract:** `ClusterCoPilot` (`rooflineos.training.v1`)

1. **Why this is a problem:** Teaching a large AI model does not fit on one chip. Training must hold stored model numbers, error signals (`gradients`), and running update history (`optimizer states`). Holding all three takes roughly `16 * params_b` GB, overflowing `80 GB` or `192 GB` on one chip. Splitting training across servers adds heavy cable traffic.
2. **Why it is hard:** Short wires inside one server (`NVLink`: `900.0` GB/s on H100 and `1800.0` GB/s on B200) carry 18x to 36x more bytes per second than cables between servers (`50` GB/s). Summing results after every layer over `50` GB/s cross-server cables leaves every calculator empty waiting on network packets.
3. **What physically changes and why it works:**
   - Keep frequent per-layer splitting strictly inside one server box's fast chip-to-chip wires (`Tensor Parallelism`). Heavy sum-and-share steps (`all-reduce`) then never touch slow cross-server cables.
   - Send coarser stage handoffs and split-up training history across slower `50` GB/s cross-server cables (`Pipeline Parallelism`, `ZeRO-3`/`FSDP`). Pass error chunks around a closed loop of chips (`Ring All-Reduce`) so cables stay busy without central bottlenecks.
   - For single-chip adaptation, freeze base numbers in compact 4-bit storage and train tiny 16-bit add-on tables (`QLoRA`). Total training storage then fits inside one chip.
4. **Which fundamental limit it hits (`waiting_or_movement` and `boundary_constraint`):** Full training history overflows one chip's storage wall. Sending frequent per-layer sync traffic over slow cross-server cables leaves calculators empty waiting for network bytes.
5. **What test proves it wrong:** Run bounded baseline and candidate training jobs on a named multi-server cluster with a pinned dataset split. Reject the placement plan if step time, cable wait, learning error drop, or checkpoint restart recovery gets worse.

### Shrinking Visual Grids Early Cuts All-Pairs Comparison Work to Fit Desktop Chips
**Family & Contract:** `FastGen` (`rooflineos.visual.v1`)

1. **Why this is a problem:** Creating sharp images and multi-second video splits the picture into tens of thousands of visual pieces (`tokens`). Standard comparison checks every piece against every other piece (`N^2`). Storage and math then grow with the square of piece count, overflowing `rtx_5090_32gb` (`32 GB`).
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

| Source Path | Inspection Scope | SHA-256 |
|---|---|---|
| `platform/backend/app/config.py` | `complete_source_read` | `c8bfac344ec4215e262eb06460c56b8b999c1006c3f7d3353a567d3e937acd58` |
| `platform/backend/app/physics/roofline.py` | `complete_source_read` | `ae969e8c5e7eedbd40409b37e7ecc16b333f8e0a826ab24578de50c7e7cb81c2` |
| `platform/backend/app/physics/serving.py` | `complete_source_read` | `fa1458037657a4b995ade0369ab9067342c1db215871a3ca4b32a193c31d26eb` |
| `platform/backend/app/physics/compression.py` | `complete_source_read` | `73bafa238e0811733bd4ee568c2906aca6534a6a68ec2f9888225ccd804de715` |
| `platform/backend/app/physics/edge.py` | `complete_source_read` | `6c64fa322157948ab1e6df98adad1ae7775b7ffdcc401e4de144271e130dad91` |
| `platform/backend/app/physics/cluster.py` | `complete_source_read` | `acdc1debe6b0cf0194e216f8bfce6b43c728d95aaa0dd8a9c127cc6ddab800bf` |
| `platform/backend/app/physics/visual.py` | `complete_source_read` | `e6010ae10eab3be1b780e124fbf352ad00098c6009bd05e24bc20bd259c27f9a` |
| `platform/backend/app/services/production_preflight.py` | `complete_source_read` | `a2c34b4dcc3a494a6d0ecfc4a0c54e0ef15d6f1b15fc140e11bc416c7d8180ac` |
| `platform/backend/app/services/router_fleet.py` | `complete_source_read` | `40323c0c5ed864b8ee84751bff2f7999c724cce682d66a097d24ea753a1d5cec` |
| `platform/backend/app/services/frontier_bridge.py` | `complete_source_read` | `1f553bdf60140f3619e6413ff3c4bac7abff64d11c02712480b9f84db42234e2` |
