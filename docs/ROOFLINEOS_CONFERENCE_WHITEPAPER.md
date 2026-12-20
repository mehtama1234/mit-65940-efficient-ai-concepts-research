# RooflineOS Hardware-Track Conference Whitepaper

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
- On `h100_sxm_80gb`, the calculator can multiply numbers **295.22** times faster than the wires can carry each byte (about 295 math operations for every byte carried). So when writing one word at a time for one person, the calculator uses only **0.34%** of its top speed and sits empty **99.66%** of the time waiting for numbers to arrive.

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

| Hardware ID | Target Name | Peak FP16 (TFLOP/s) | Memory BW (TB/s) | Ridge Point (FLOP/B) | Memory (GB) | NVLink (GB/s) | `b_spec_off` | B=1 Util (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `h100_sxm_80gb` | NVIDIA H100 SXM (80 GB) | 989.0 | 3.35 | 295.22 | 80.0 | 900.0 | 24 | 0.34% |
| `b200_192gb` | NVIDIA B200 (192 GB) | 2250.0 | 8.0 | 281.25 | 192.0 | 1800.0 | 28 | 0.36% |
| `rtx_5090_32gb` | NVIDIA RTX 5090 (32 GB) | 419.0 | 1.79 | 234.08 | 32.0 | 64.0 | 16 | 0.43% |
| `apple_m4_max_128gb` | Apple M4 Max Unified (128 GB) | 54.0 | 0.546 | 98.9 | 128.0 | 0.0 | 8 | 1.01% |
| `jetson_thor_128gb` | NVIDIA Jetson Thor (128 GB) | 250.0 | 0.273 | 915.75 | 128.0 | 0.0 | 12 | 0.11% |
| `cortex_m7_256kb` | ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash) | 0.0005 | 0.002 | 0.25 | 0.00025 | 0.0 | 1 | 100.0% |

What these catalog numbers show directly:
- On `h100_sxm_80gb`, writing one word in 16-bit format uses only **0.34%** of top calculator speed because the chip needs **295.22 math operations per byte** carried to keep its calculator busy.
- On `b200_192gb`, both top calculator speed (`2250.0` TFLOP/s) and wire carrying speed (`8.0` TB/s) increase together, placing its balance point at **281.25 math operations per byte**.
- On `jetson_thor_128gb`, wire carrying speed (`0.273` TB/s) is much smaller relative to top calculator speed (`250.0` TFLOP/s), pushing its balance point up to **915.75 math operations per byte**.
- On `cortex_m7_256kb`, total chip storage size (`256 KB` working memory and `1 MB` permanent storage) is the hard wall long before calculator speed matters.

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
   - Have a tiny helper model guess a few upcoming words and let the main chip check them together only while active users stay below the chip's cutoff (`b_spec_off=24` on H100 and `28` on B200). Turn guessing off at that cutoff, and require traffic to drop lower before turning it back on (`0 <= b_on < b_off`), so checking wrong guesses never delays real users when the calculator is full (hysteresis-gated speculative decoding).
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
1. **Why this is a problem:** Tiny sensor chips inside cameras, wearables, and small robots have almost no working memory. For example, `cortex_m7_256kb` has only `256 KB` of working memory (SRAM) and `1 MB` of permanent storage (flash). Even when a small AI model's stored numbers fit inside `1 MB` of permanent storage, its first few photo-processing steps create temporary pixel grids larger than `256 KB` of working memory.
2. **Why it is hard:** A bare sensor chip has no backup disk to spill extra data onto. If peak working memory crosses `256 KB` by even one byte, the program crashes immediately instead of slowing down.
3. **What physically changes and why it works:**
   - Process the first few heavy photo steps in small `4x4` pixel squares at a time instead of the whole photo at once, keeping temporary numbers small enough to fit inside `256 KB` of working memory (MCUNetV2 patch-based scheduling).
   - Generate fixed machine instructions ahead of time that overwrite each finished color channel in place during single-channel image filters, removing extra temporary copies (TinyEngine AOT in-place codegen).
   - Train one shared parent network and extract smaller sub-networks sized to each board's exact working memory, permanent storage, and timing budget, from tiny `cortex_m7_256kb` sensors up to `jetson_thor_128gb` robotics boards (Once-for-All supernet search).
4. **Which fundamental limit it hits (`boundary_constraint`):** Hard physical working memory capacity is a strict wall; crossing `256 KB` causes an immediate out-of-memory crash on bare sensor silicon.
5. **What test proves it wrong:** Run full-photo binaries against `4x4` square-scheduled binaries on a named sensor board (or explicit cycle-accurate simulator) with a pinned camera workload. If peak working memory exceeds `256 KB` or frame-to-frame timing misses the control-loop deadline, the build fails.

### 2.4 Cluster — `ClusterCoPilot` (`rooflineos.training.v1`)
1. **Why this is a problem:** Teaching (training) a large AI model does not fit on one chip. During training, the chip must hold the billions of stored model numbers, the error signals showing how to nudge each number (gradients), and the running update history used to steer learning (optimizer states). Holding all three in full takes roughly `16 * params_b` GB of storage, overflowing `80 GB` or `192 GB` on one chip. Splitting training across multiple server machines adds heavy data traffic over cables between chips.
2. **Why it is hard:** Short wires linking chips inside one server box (NVLink: `900.0` GB/s on H100 and `1800.0` GB/s on B200) carry 18x to 36x more bytes per second than network cables linking separate server boxes (`50` GB/s). If a training split forces chips to sum up and share results after every single layer over `50` GB/s cross-server cables, every calculator sits empty waiting for network packets.
3. **What physically changes and why it works:**
   - Keep frequent per-layer splitting strictly inside one server box's fast chip-to-chip wires so heavy sum-and-share steps (all-reduce) never touch slow cables between servers (intra-node Tensor Parallelism, or TP).
   - Send only coarser stage-to-stage handoffs and split-up training history across the slower `50` GB/s cables between servers (Pipeline Parallelism, or PP, and ZeRO-3/FSDP), and pass error-signal chunks around a closed loop of chips so every cable stays busy without waiting at one central chip (Ring All-Reduce).
   - When adapting a model on a single chip, freeze the original billions of numbers in compact 4-bit storage and train only small 16-bit add-on adjustment tables (rank-16 BF16 adapters), keeping total storage inside one chip's memory (QLoRA).
4. **Which fundamental limit it hits (`waiting_or_movement` and `boundary_constraint`):** Full training history overflows one chip's storage capacity, and sending frequent per-layer sync traffic over slow cross-server cables leaves calculators empty waiting for network bytes.
5. **What test proves it wrong:** Run bounded baseline and candidate training jobs on a named multi-server cluster with a pinned dataset split. If step time, time waiting on cables, learning error drop, or recovery after a saved checkpoint restart gets worse, reject the placement plan.

### 2.5 Visual — `FastGen` (`rooflineos.visual.v1`)
1. **Why this is a problem:** Creating sharp images and multi-second video breaks the picture into tens of thousands of tiny visual pieces (tokens). Standard comparison checks every piece against every other piece, so storage and math grow with the square of the piece count (`N^2`), overflowing desktop chip storage such as `rtx_5090_32gb` (`32 GB`).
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
