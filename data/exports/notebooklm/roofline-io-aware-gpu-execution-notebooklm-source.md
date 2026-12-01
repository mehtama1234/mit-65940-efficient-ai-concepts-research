# mit-65940-efficient-ai-concepts-research — Why do fast AI chips spend most of their time waiting on memory wires instead of doing math?

# Wave 1 · Pillar 1: Hardware Roofline, IO-Aware GPU Execution & TinyEngine Codegen

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-01.txt` (91 slides) — SHA-256 `8d3bc58a2bb78d2e…`
- `raw-material/slides/text/lec-02.txt` (86 slides) — SHA-256 `d29a07d9ecf7f781…`
- `raw-material/slides/text/lec-11.txt` (79 slides) — SHA-256 `8a58d3a044187dc1…`
- `raw-material/labs/lab1_gpu_basics_README.md` — SHA-256 `854c75e157aee9ce…`
- `analysis/why-ladder/roofline-arithmetic-intensity-wall.json` — SHA-256 `fbda2d37636eafba…`
- `analysis/why-ladder/gpu-profiling-cuda-graphs-flashattention.json` — SHA-256 `28a9d58729716b9e…`
- `analysis/why-ladder/compiler-codegen-tinyengine-parallelism.json` — SHA-256 `a27c16956840262c…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 1, 2, and 11 alongside Lab 1 (`lab1_gpu_basics_README.md`).
- **Lecture 1 (`lec-01.txt`):** Motivates cloud and edge hardware scaling (MCUs, Jetson Orin/Thor, laptops), TinyChat, VLM/diffusion workloads, and the three pillars of deep learning efficiency.
- **Lecture 2 (`lec-02.txt`):** Establishes convolution/pooling/ResNet-50 primitives and proves why `#Parameters` and `MACs/FLOPs` alone fail to predict wall-clock latency, contrasting latency vs. throughput and introducing arithmetic intensity.
- **Lab 1 (`lab1_gpu_basics_README.md`):** Profiles real GPU timelines (`trace.json`), Roofline bottlenecks, CUDA Graph capture to eliminate CPU launch stalls, and FlashAttention IO-aware on-chip SRAM tiling.
- **Lecture 11 (`lec-11.txt`):** Covers ahead-of-time model-specific code generation (`TinyEngine`), in-place depthwise convolution, loop tiling, loop unrolling, SIMD, multithreading, CUDA/Tensor Cores, im2col, and Winograd convolution.

## First-Principles Causal Chain
1. Off-chip DRAM/HBM transfers cost orders of magnitude more latency and energy than on-chip arithmetic.
2. When a layer's arithmetic intensity (FLOPs/byte) sits below the chip's roofline ridge point (e.g., B=1 decode GEMV at ~1.0 FLOP/byte on an H100-class ridge of ~295 FLOPs/byte), Tensor Cores sit >99% idle waiting on memory wires.
3. Unfused kernels compound this wall by writing intermediate tables back to HBM and stalling between host-side launches.
4. SRAM-tiled fusion (FlashAttention), static launch replay (CUDA Graphs), and ahead-of-time model-specific codegen with in-place buffers (TinyEngine) directly shrink bytes moved and launch pauses without altering exact math.

## Evidence Boundaries
Verified local slides and Lab 1 specs establish the Roofline, CUDA Graph, FlashAttention, and TinyEngine mechanisms; deterministic H100-class arithmetic intensity scaling is reproduced in `labs/lab01_roofline_io_aware_gpu_execution.py`.
## Mathematical Derivations & Hardware Equations
1. **Roofline Attainable Performance:**
   - Arithmetic Intensity: `I = FLOPs / Bytes_HBM`
   - Ridge Point: `I_ridge = P_peak / B_HBM` (on H100 FP16: `989 TFLOP/s / 3.35 TB/s ≈ 295.2 FLOPs/byte`)
   - Attainable Compute: `P_attained = min(P_peak, I * B_HBM)`
   - For linear projection `Y = X W` with `X ∈ R^{B×H}`, `W ∈ R^{H×H}` in FP16 (`2` bytes/elem):
     `I(B) = (2 B H^2) / (2 (2 B H + H^2)) = B H / (2 B + H)`.
     At `B = 1, H = 4096`: `I(1) ≈ 1.0 FLOP/byte` → `P_attained ≈ 3.35 TFLOP/s` (`0.34%` of peak!).
2. **FlashAttention Online Softmax Tiling (SRAM-Resident):**
   - Naive attention materializes `S = Q K^T ∈ R^{N×N}` and `P = softmax(S)` in HBM: `O(N d + N^2)` HBM reads/writes.
   - Tiled FlashAttention keeps blocks `Q_i ∈ R^{B_r×d}`, `K_j, V_j ∈ R^{B_c×d}` in on-chip SRAM and updates running max `m` and normalizer `l`:
     ```text
     m_new = max(m_old, rowmax(S_ij))
     P_tilde = exp(S_ij - m_new)
     l_new = exp(m_old - m_new) * l_old + rowsum(P_tilde)
     O_new = diag(l_new)^(-1) * (diag(l_old) * exp(m_old - m_new) * O_old + P_tilde @ V_j)
     ```
   - Total HBM traffic drops to `O(N^2 d^2 / M_SRAM)` — `17.0×` lower at `N = 4096, d = 128`.
3. **TinyEngine Ahead-of-Time Codegen & In-Place Depthwise Conv (Lec 11):**
   - Standard depthwise conv allocates input `[H, W, C]` + output `[H, W, C]` (`2 H W C` bytes).
   - In-place depthwise conv overwrites channel `c` into the input buffer using one single-channel scratch buffer (`H W` bytes), cutting peak SRAM nearly `2×`.
   - Loop tiling (`T_m, T_n, T_k`) sizes inner GEMM tiles to L1/registers so `T_m T_k + T_k T_n + T_m T_n <= Cache_size`.

---

# Why do fast AI chips spend most of their time waiting on memory wires instead of doing math?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** carry, desk, wait, reuse, pause, speed

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can a smaller model with fewer math steps still run slower on a fast chip than a heavier model?

Every number must be carried from slow storage to a fast local desk before the chip can work on it. If the chip does only one quick step per number and pauses between tiny calls, workers wait by the door most of the time. Real speed jumps only when you reuse numbers on the desk and cut extra trips, unless the work is already big enough to keep every math unit busy.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Evaluating layers by arithmetic intensity (ops per byte) on a roofline curve, tiling attention inside fast on-chip SRAM (FlashAttention), capturing static steps in CUDA Graphs, and compiling model-specific code with in-place buffers (TinyEngine).
2. **Why it helps:** Keeping active tiles on fast on-chip SRAM avoids repeated off-chip HBM round-trips, CUDA Graphs eliminate CPU launch stalls, and TinyEngine strips runtime interpreter metadata and duplicate buffers.
3. **Why that matters:** Moving one byte from off-chip DRAM/HBM takes orders of magnitude more time and energy than doing a multiply-add, so low-reuse ops leave compute cores sitting idle waiting on memory wires.
4. **Simple picture:** Picture a fast chef who can chop ten carrots per second standing idle because one narrow hallway only lets a helper carry one carrot from the distant pantry at a time.
5. **What would disprove it:** If cutting off-chip memory bandwidth in half leaves single-token decode latency unchanged while math units stay near 100% busy, then data movement is not the limiting wall.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Washing one plate at a time by walking to the pantry for a drop of soap per plate, versus bringing the whole soap bottle to the sink once for a stack of fifty plates.
- **Where the analogy breaks:** A kitchen counter holds arbitrary bottles, whereas on-chip GPU SRAM has a strict fixed kilobyte budget that forces exact tile dimensions and online rescaling of running softmax sums.
- **Boundary / counterexample:** Once batch size or reuse pushes arithmetic intensity above the chip's ridge point, memory waiting disappears and raw math throughput becomes the true ceiling.
- **Transfer puzzle:** A team splits a 5-step image filter into five separate GPU calls that each write the full image back to main memory; profiling shows the GPU is busy only 35% of the time. *Predict why cutting floating-point precision alone barely helps, and name the two execution changes that recover speed.*
  - *Strong answer:* Explains the workload is memory-movement and launch-overhead bound; recommends fusing the five steps into one SRAM/register-tiled kernel and capturing static launches with a CUDA Graph.
  - *Common misconception:* Assumes shrinking math precision or buying faster math cores will speed up five un-fused main-memory round-trips.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Roofline Arithmetic Intensity (FLOPs/Byte)** (How many math steps the chip finishes for each byte carried from storage), **FlashAttention IO-Aware SRAM Tiling** (Keeping small blocks on the fast local desk to avoid slow warehouse trips), **CUDA Graphs & TinyEngine Codegen** (Bundling fixed steps ahead of time to remove launch pauses and runtime overhead)
- **Source:** `research/deep-surveys/roofline-io-aware-gpu-execution.md` (SHA-256: `fb86a47bce07c3ae…`)
- **What proof does not establish:** Slides and Lab 1 establish the Roofline, FlashAttention, CUDA Graph, and TinyEngine mechanisms; exact speedups depend on target GPU/MCU cache sizes and batch regime.
