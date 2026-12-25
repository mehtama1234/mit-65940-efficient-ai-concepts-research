# Moving Stored Weights Over Memory Wires Leaves Fast AI Calculators Idle Most of the Time

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does a fast AI chip sit over 99% idle when writing one word at a time, even when its math units can run nearly a thousand trillion operations per second?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-01.txt` (91 slides) — SHA-256 `8d3bc58a2bb78d2e…`
- `raw-material/slides/text/lec-02.txt` (86 slides) — SHA-256 `d29a07d9ecf7f781…`
- `raw-material/slides/text/lec-11.txt` (79 slides) — SHA-256 `8a58d3a044187dc1…`
- `raw-material/labs/lab1_gpu_basics_README.md` — SHA-256 `854c75e157aee9ce…`
- `analysis/why-ladder/roofline-arithmetic-intensity-wall.json` — SHA-256 `fbda2d37636eafba…`
- `analysis/why-ladder/gpu-profiling-cuda-graphs-tiled fast-memory attention.json` — SHA-256 `28a9d58729716b9e…`
- `analysis/why-ladder/compiler-codegen-tinyengine-parallelism.json` — SHA-256 `a27c16956840262c…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 1, 2, and 11 alongside Lab 1 (`raw-material/labs/lab1_gpu_basics_README.md`).

- **Lecture 1 (`raw-material/slides/text/lec-01.txt`):** Motivates cloud and edge hardware scaling across microcontrollers, Jetson Orin/Thor, and laptops, covering TinyChat, vision-language and image-generation workloads, and the three pillars of efficient AI.
- **Lecture 2 (`raw-material/slides/text/lec-02.txt`):** Establishes convolution, pooling, and ResNet-50 building blocks and shows why parameter count and math-operation count alone fail to predict wall-clock wait time, contrasting single-item delay against batch throughput and introducing math-per-byte density.
- **Lab 1 (`raw-material/labs/lab1_gpu_basics_README.md`):** Profiles real chip timelines (`trace.json`), wire-vs-math bottlenecks, static launch replay (CUDA Graphs) to remove host launch stalls, and on-chip fast-scratchpad tiled attention.
- **Lecture 11 (`raw-material/slides/text/lec-11.txt`):** Covers ahead-of-time model-specific code generation (`TinyEngine`), in-place depthwise convolution, loop tiling, loop unrolling, vector instructions, multithreading, chip math units, `im2col`, and Winograd convolution.

## First-Principles Causal Chain

1. Off-chip main memory transfers cost far more time and energy than on-chip arithmetic.
2. When a layer's math-per-byte ratio sits below the chip's balance point (for example, single-user decoding at roughly 1.0 math operation per byte on an H100-class balance point of 295.22 math operations per byte), fast matrix math units sit over 99% idle waiting on memory wires.
3. Unfused chip routines worsen this wait by writing intermediate score tables back to slow main memory and stalling between host-side launches.
4. Keeping attention tiles inside fast on-chip scratchpad memory, replaying static launch graphs (CUDA Graphs), and generating ahead-of-time model-specific code with in-place buffers (`TinyEngine`) directly shrink bytes moved and launch pauses without changing exact math.

## Evidence Boundaries

Verified local slides and Lab 1 specs establish the roofline model, CUDA Graph replay, on-chip tiled attention, and `TinyEngine` mechanisms. Deterministic H100-class math-per-byte scaling is reproduced in `labs/lab01_roofline_io_aware_gpu_execution.py`.

## Mathematical Derivations & Hardware Equations

1. **Roofline Attainable Speed:**
   - Math-per-byte ratio: `I = FLOPs / Bytes_HBM`
   - Balance point: `I_ridge = P_peak / B_HBM` (on H100 16-bit math: `989 trillion math steps per second / 3.35 TB/s ≈ 295.22 FLOPs/byte`)
   - Attainable compute: `P_attained = min(P_peak, I * B_HBM)`
   - For linear projection `Y = X W` with `X ∈ R^{B×H}`, `W ∈ R^{H×H}` in 16-bit floats (`2` bytes per number):
     `I(B) = (2 B H^2) / (2 (2 B H + H^2)) = B H / (2 B + H)`.
     At `B = 1, H = 4096`: `I(1) ≈ 1.0 FLOP/byte` → `P_attained ≈ 3.35 trillion math steps per second` (`0.34%` of peak).
2. **Online Softmax Tiling (Scratchpad-Resident Attention):**
   - Naive attention writes `S = Q K^T ∈ R^{N×N}` and `P = softmax(S)` to slow main memory: `O(N d + N^2)` reads and writes.
   - Tiled attention keeps blocks `Q_i ∈ R^{B_r×d}`, `K_j, V_j ∈ R^{B_c×d}` in fast on-chip scratchpad memory and updates running max `m` and normalizer `l`:
     ```text
     m_new = max(m_old, rowmax(S_ij))
     P_tilde = exp(S_ij - m_new)
     l_new = exp(m_old - m_new) * l_old + rowsum(P_tilde)
     O_new = diag(l_new)^(-1) * (diag(l_old) * exp(m_old - m_new) * O_old + P_tilde @ V_j)
     ```
   - Total slow-memory traffic drops to `O(N^2 d^2 / M_SRAM)` — `17.0×` lower at `N = 4096, d = 128` (`68.0 MB` down to `4.0 MB`).
3. **TinyEngine Ahead-of-Time Codegen & In-Place Depthwise Convolution (Lecture 11):**
   - Standard depthwise convolution allocates input `[H, W, C]` plus output `[H, W, C]` (`2 H W C` bytes).
   - In-place depthwise convolution overwrites channel `c` into the input buffer using one single-channel scratch buffer (`H W` bytes), cutting peak fast-memory usage nearly `2×`.
   - Loop tiling (`T_m, T_n, T_k`) sizes inner matrix-multiply tiles to fit L1 cache and registers so `T_m T_k + T_k T_n + T_m T_n <= Cache_size`.
