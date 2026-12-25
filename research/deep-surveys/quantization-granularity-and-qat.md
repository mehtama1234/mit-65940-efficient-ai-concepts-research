# Packing Weights Into Small Groups Isolates Outliers and Preserves Signal in 4-Bit Arithmetic

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `information`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does a single unusually large weight ruin the accuracy of an entire layer when numbers are rounded to 4 bits, and how does grouping shrink that error?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-05.txt` (70 slides) — SHA-256 `266a993a6091b8ee…`
- `raw-material/slides/text/lec-06.txt` (80 slides) — SHA-256 `f12a86891a407431…`
- `analysis/lectures/lec-05.md` — SHA-256 `b189458d0088102d…`
- `analysis/lectures/lec-06.md` — SHA-256 `1c52fe79a99affec…`
- `analysis/why-ladder/linear-number-rounding-granularity-qat.json` — SHA-256 `7c2f4f05eb3e8c6d…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 5 and 6 (and Lab 4 on low-bit number packing).

- **Lecture 5 (`raw-material/slides/text/lec-05.txt`):** Introduces floating-point versus integer number formats, K-Means weight clustering (Deep Compression), affine linear scaling `r = S(q - Z)`, and integer-only matrix multiplication and fully-connected layers.
- **Lecture 6 (`raw-material/slides/text/lec-06.txt`):** Extends integer arithmetic to convolution, compares post-training granularities (whole-array, per-channel, per-group), range calibration (Min-Max, entropy/distribution-drift divergence, MSE), rounding-aware training (QAT with Straight-Through Estimator), binary and ternary networks (BNN, TTQ), and mixed-precision search (HAQ).

## First-Principles Causal Chain

1. Shrinking bit-width from 32 bits to 8 or 4 bits exponentially reduces the count of discrete representable levels (`2^b`).
2. Under whole-array scaling, a single large outlier stretches the step size `S` across all channels, crushing normal values to zero and erasing real signal information.
3. Tighter grouping (per-channel or small per-group scales), MSE or entropy clipping calibration, and rounding-aware training align discrete levels to the real number spread while keeping integer math fast.

## Evidence Boundaries

Lectures 5 and 6 derive integer-only linear operators, post-training calibration, rounding-aware training, and HAQ mixed precision. Whole-array versus per-group 4-bit error under `50×` outliers is reproduced deterministically in `labs/lab03_quantization_granularity_and_qat.py`.

## Mathematical Derivations & Hardware Equations

1. **Affine Linear Scaling (Lecture 5):**
   - Mapping: `r = S (q - Z)`, where `S = (r_max - r_min) / (q_max - q_min)` and `Z = round(q_min - r_min / S)`.
   - **Integer-Only Matrix Multiplication (`Y = X W + b`):**
     ```text
     q_Y = Z_Y + (S_X S_W / S_Y) * [ Σ_k (q_X - Z_X)(q_W - Z_W) + q_b ]
     ```
     Because `M = S_X S_W / S_Y ∈ (0, 1)` is fixed offline, hardware approximates `M ≈ 2^(-n) M_0` with an integer multiply and arithmetic right-shift (`>> n`) — zero floating-point ops at runtime.
2. **Range Calibration (Lecture 6):**
   - **Min-Max:** Zero clipping error, maximal rounding noise under outliers (`Δ = (r_max - r_min) / (2^b - 1)`).
   - **MSE / distribution-drift (Entropy) Calibration:** Search clipping threshold `α < r_max` minimizing `E[(x - Q_α(x))^2]` or `D_KL(P || Q_α)` to trade rare tail clipping for dense core resolution.
3. **Rounding-Aware Training & Straight-Through Estimator (STE):**
   - Forward: `w_q = S * (clamp(round(w / S) + Z, q_min, q_max) - Z)`.
   - Backward (STE): `∂w_q / ∂w = 1` inside `[r_min, r_max]` and `0` outside, letting gradient descent update 32-bit shadow weights around discrete rounding noise.
4. **Per-Group Isolation (Lab 3):**
   - Under `50×` outliers, whole-array 4-bit rounding yields `0.25027` MSE, whereas `G = 32` drops MSE to `0.13045` and `G = 16` drops MSE to `0.07159` (`3.5×` lower error).
