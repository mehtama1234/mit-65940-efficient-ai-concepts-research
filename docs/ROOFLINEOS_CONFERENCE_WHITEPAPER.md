# RooflineOS Hardware-Track Conference Whitepaper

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
- Because carrying bytes across those wires is slow compared to doing math, the math units on `h100_sxm_80gb` use only **0.34%** of their peak speed and sit idle **99.66%** of the time waiting for bytes to arrive.

### What Changes the Bottleneck
If the chip processes many users together, or checks several guessed words at once, it reads the stored model numbers from main memory only once and reuses them for many math operations. Once the math done per byte crosses the chip's balance point (**ridge point**), the speed limit flips from wire speed (memory bandwidth) to math speed (compute throughput).

### What Simple Single-Chip Math Leaves Out
Real chips have multiple on-chip cache layers, instruction scheduling limits, and different math speeds for different number formats. Single-chip wire speed also does not capture slow cables between separate GPUs or heat limits on small edge boards.

### Pinned Hardware Catalog (`platform/backend/app/config.py`)
All numbers below come directly from `HARDWARE_CATALOG` and deterministic calculations from `compute_roofline(batch_tokens=1, hidden_dim=4096, bytes_per_elem=2)`. They are catalog specs and analytical models, not measured silicon benchmarks:

| Hardware ID | Target Name | Peak FP16 (TFLOP/s) | Memory BW (TB/s) | Ridge Point (FLOP/B) | Memory (GB) | NVLink (GB/s) | `b_spec_off` | B=1 Util (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `h100_sxm_80gb` | NVIDIA H100 SXM (80 GB) | 989.0 | 3.35 | 295.22 | 80.0 | 900.0 | 24 | 0.34% |
| `b200_192gb` | NVIDIA B200 (192 GB) | 2250.0 | 8.0 | 281.25 | 192.0 | 1800.0 | 28 | 0.36% |
| `rtx_5090_32gb` | NVIDIA RTX 5090 (32 GB) | 419.0 | 1.79 | 234.08 | 32.0 | 64.0 | 16 | 0.43% |
| `apple_m4_max_128gb` | Apple M4 Max Unified (128 GB) | 54.0 | 0.546 | 98.9 | 128.0 | 0.0 | 8 | 1.01% |
| `jetson_thor_128gb` | NVIDIA Jetson Thor (128 GB) | 250.0 | 0.273 | 915.75 | 128.0 | 0.0 | 12 | 0.11% |
| `cortex_m7_256kb` | ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash) | 0.0005 | 0.002 | 0.25 | 0.00025 | 0.0 | 1 | 100.0% |

What these catalog numbers show directly:
- On `h100_sxm_80gb`, writing one word in 16-bit format (FP16) uses only **0.34%** of peak math speed because the chip needs **295.22 math operations per byte** to keep its math units full.
- On `b200_192gb`, both peak math speed (`2250.0` TFLOP/s) and main memory wire speed (`8.0` TB/s) increase together, placing its balance point at **281.25 math operations per byte**.
- On `jetson_thor_128gb`, memory wire speed (`0.273` TB/s) is much smaller relative to peak math speed (`250.0` TFLOP/s), pushing its balance point up to **915.75 math operations per byte**.
- On `cortex_m7_256kb`, total chip memory capacity (`256 KB` working RAM / `1 MB` flash storage) is the hard wall long before math speed matters.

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
   - Guess extra words ahead of time only while active batch size is below the chip's cutoff (`b_spec_off=24` on H100 and `28` on B200), and turn guessing off with a deadband (`0 <= b_on < b_off`, hysteresis-gated speculative decoding) once the math units are full so rejected guesses never slow down real users.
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
1. **Why this is a problem:** Small microcontrollers in sensors and robots have almost no working memory. For example, `cortex_m7_256kb` has only `256 KB` of working RAM (SRAM) and `1 MB` of flash storage. Even when a small neural network's weights fit inside `1 MB` of flash, its first few image layers create intermediate pixel maps that exceed `256 KB` of working RAM.
2. **Why it is hard:** A bare-metal microcontroller has no virtual memory and no swap disk. If peak working memory crosses `256 KB` by even one byte, the program crashes immediately instead of slowing down.
3. **What physically changes and why it works:**
   - Process the first few heavy image layers on small `4x4` spatial tiles at a time instead of the whole image at once (MCUNetV2 patch-based scheduling), shrinking the largest temporary pixel buffer to fit inside `256 KB` RAM.
   - Generate fixed machine code ahead of time that overwrites old channel buffers in place during depthwise convolutions (TinyEngine AOT in-place codegen), removing extra temporary copies.
   - Search one shared parent network to extract sub-networks sized to each board's exact RAM, flash, and latency budget (Once-for-All supernet search) across devices from `cortex_m7_256kb` up to `jetson_thor_128gb`.
4. **Which fundamental limit it hits (`boundary_constraint`):** Hard physical SRAM capacity is a strict wall; crossing `256 KB` causes an immediate out-of-memory failure on bare-metal silicon.
5. **What test proves it wrong:** Run full-frame versus `4x4` patch-scheduled compiled binaries on a named microcontroller board (or explicit cycle-accurate emulator) with a pinned sensor workload. If peak working RAM exceeds `256 KB` or frame time jitter breaks the control-loop deadline, the build fails.

### 2.4 Cluster — `ClusterCoPilot` (`rooflineos.training.v1`)
1. **Why this is a problem:** Large models do not fit on one GPU during training. Storing unsharded weights, gradients, and optimizer states takes roughly `16 * params_b` GB of memory, overflowing `80 GB` or `192 GB` of chip memory. Splitting training across multiple servers adds heavy network transfers between GPUs.
2. **Why it is hard:** Wires inside one server node (NVLink: `900.0` GB/s on H100, `1800.0` GB/s on B200) carry 18x to 36x more bytes per second than cables between separate server nodes (`50` GB/s). If a training split sends frequent per-layer synchronization over `50` GB/s inter-node cables, every GPU stalls waiting for network packets.
3. **What physically changes and why it works:**
   - Keep layer-splitting communication strictly inside one server's fast NVLink wires (intra-node Tensor Parallelism) so frequent all-reduce sums never touch slow cross-server cables.
   - Place coarser stage-to-stage handoffs and split optimizer storage across the slower `50` GB/s cross-server links (Pipeline Parallelism and ZeRO-3/FSDP), and pass gradient chunks in a ring (Ring All-Reduce) so every link stays busy without one central bottleneck.
   - For single-GPU fine-tuning, freeze base weights in 4-bit storage and train only small 16-bit adapter matrices (QLoRA: 4-bit NF4 base + rank-16 BF16 adapters), keeping total memory inside one chip's HBM.
4. **Which fundamental limit it hits (`waiting_or_movement` and `boundary_constraint`):** Unsharded optimizer states exceed per-GPU HBM capacity, and sending frequent sync traffic over slow inter-node cables leaves math units idle waiting for network bytes.
5. **What test proves it wrong:** Run bounded baseline and candidate training jobs on a named multi-node cluster with a pinned dataset split. If step time, communication wait fraction, loss convergence, or checkpoint-restart recovery regresses, reject the placement plan.

### 2.5 Visual — `FastGen` (`rooflineos.visual.v1`)
1. **Why this is a problem:** Generating high-resolution images and multi-second video creates tens of thousands of visual tokens. Standard attention compares every token against every other token, so memory and math grow with the square of token count (`N^2`), overflowing consumer GPU memory such as `rtx_5090_32gb` (`32 GB`).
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
