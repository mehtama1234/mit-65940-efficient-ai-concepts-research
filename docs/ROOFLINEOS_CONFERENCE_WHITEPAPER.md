# RooflineOS Hardware-Track Conference Whitepaper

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

| Hardware ID | Target Name | Peak FP16 (TFLOP/s) | Memory BW (TB/s) | Ridge Point (FLOP/B) | Memory (GB) | NVLink (GB/s) | `b_spec_off` | B=1 Util (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `h100_sxm_80gb` | NVIDIA H100 SXM (80 GB) | 989.0 | 3.35 | 295.22 | 80.0 | 900.0 | 24 | 0.34% |
| `b200_192gb` | NVIDIA B200 (192 GB) | 2250.0 | 8.0 | 281.25 | 192.0 | 1800.0 | 28 | 0.36% |
| `rtx_5090_32gb` | NVIDIA RTX 5090 (32 GB) | 419.0 | 1.79 | 234.08 | 32.0 | 64.0 | 16 | 0.43% |
| `apple_m4_max_128gb` | Apple M4 Max Unified (128 GB) | 54.0 | 0.546 | 98.9 | 128.0 | 0.0 | 8 | 1.01% |
| `jetson_thor_128gb` | NVIDIA Jetson Thor (128 GB) | 250.0 | 0.273 | 915.75 | 128.0 | 0.0 | 12 | 0.11% |
| `cortex_m7_256kb` | ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash) | 0.0005 | 0.002 | 0.25 | 0.00025 | 0.0 | 1 | 100.0% |

Notice the physical gap:
- On `h100_sxm_80gb`, single-token FP16 decode sits at **0.34%** of peak compute because its ridge point is **295.22 FLOP/byte**.
- On `b200_192gb`, both peak compute (`2250.0` TFLOP/s) and HBM bandwidth (`8.0` TB/s) scale up, leaving the ridge point at **281.25 FLOP/byte**.
- On `jetson_thor_128gb`, bandwidth (`0.273` TB/s) lags compute (`250.0` TFLOP/s), pushing the ridge point to **915.75 FLOP/byte**.
- On `cortex_m7_256kb`, hard memory capacity (`256 KB` SRAM / `1 MB` Flash) is the primary wall before arithmetic speed matters.

---

## 2. Deep 5-Whys Across All 5 Hardware Families

Every RooflineOS hardware family climbs a 5-rung Why-Ladder down to one of six fundamental limits (`information`, `waiting_or_movement`, `feedback_or_delay`, `sample_support`, `boundary_constraint`, or `incentive_or_proxy_gap`).

### 2.1 Serving — `ElasticServe` (`rooflineos.serving.v1`)
1. **What changed:** Combines block-paged KV memory (`block_size=16`), DuoAttention retrieval/streaming head splitting, Prefill/Decode (PD) disaggregation, and hysteresis-gated speculative decoding (`0 <= b_on < b_off`, with `b_spec_off=24` on H100 and `28` on B200).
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
1. **What changed:** Applies MCUNetV2 `4x4` patch-based early-stage scheduling, TinyEngine Ahead-of-Time (AOT) in-place depthwise code generation, and Once-for-All (OFA) supernet search across heterogeneous boards (`256 KB` SRAM / `1 MB` Flash on `cortex_m7_256kb`).
2. **Why it helps:** Early convolutional layers emit huge activation tensors that overflow `256 KB` SRAM even when weights fit in Flash; computing small spatial patches first and overwriting buffers in place keeps peak working memory under the SRAM ceiling.
3. **Why that matters (`fundamental_limit: boundary_constraint`):** On a bare-metal microcontroller with no virtual memory or swap, exceeding `256 KB` SRAM causes an immediate hard crash rather than a slowdown.
4. **Simple picture:** Painting a large wall one small tile at a time on a tiny workbench so the wet panels never spill off the table.
5. **Disproof test:** Run full-frame versus `4x4` patch-scheduled compiled binaries on a named MCU board (or explicit cycle-accurate emulator) with a pinned sensor workload. If peak SRAM exceeds budget or deadline jitter breaches the control loop budget, the plan fails.

### 2.4 Cluster — `ClusterCoPilot` (`rooflineos.training.v1`)
1. **What changed:** Places Tensor Parallelism (TP) strictly inside intra-node NVLink domains (`900.0` GB/s on H100, `1800.0` GB/s on B200), pushes Pipeline Parallelism (PP) and ZeRO-3/FSDP across slower inter-node links (`50` GB/s), uses Ring All-Reduce, and offers QLoRA (4-bit NF4 base + rank-16 BF16 adapters) for single-GPU post-training.
2. **Why it helps:** Intra-node links carry 18x–36x more bandwidth than inter-node links; keeping all-reduce-heavy TP inside the node avoids cross-rack stalls, while sharding optimizer states (`16 * params_b` GB unsharded) fits large models within per-GPU HBM.
3. **Why that matters (`fundamental_limit: waiting_or_movement` and `boundary_constraint`):** Unsharded optimizer states overflow HBM capacity, and placing frequent synchronization over slow inter-node cables leaves GPUs waiting on network packets.
4. **Simple picture:** Putting teammates who must talk every second at the same desk, and only sending finished folders between floors.
5. **Disproof test:** Run bounded baseline and candidate training jobs on a named multi-node cluster with a pinned dataset split. If step time, communication overhead, convergence, or checkpoint-restart recovery regresses, reject the placement.

### 2.5 Visual — `FastGen` (`rooflineos.visual.v1`)
1. **What changed:** Pairs deep-compression autoencoders (DC-AE `32x`/`64x` versus `8x` VAE) with SANA ReLU Linear Attention `O(N*d)`, Radial Attention `O(N log N)` for long video, VAR/HART 10-scale next-scale prediction, and SVDQuant W4A4 weights (`rtx_5090_32gb` consumer-GPU VRAM envelope).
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
