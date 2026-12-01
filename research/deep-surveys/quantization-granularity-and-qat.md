# Wave 1 · Pillar 3: Linear Quantization Granularity, Dynamic Range Calibration & QAT

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `information`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-05.txt` (70 slides) — SHA-256 `266a993a6091b8ee…`
- `raw-material/slides/text/lec-06.txt` (80 slides) — SHA-256 `f12a86891a407431…`
- `analysis/lectures/lec-05.md` — SHA-256 `b189458d0088102d…`
- `analysis/lectures/lec-06.md` — SHA-256 `1c52fe79a99affec…`
- `analysis/why-ladder/linear-quantization-granularity-qat.json` — SHA-256 `7c2f4f05eb3e8c6d…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 5 and 6 (and Lab 4: Quantization).
- **Lecture 5 (`lec-05.txt`):** Introduces floating-point vs. integer representations, K-Means weight quantization (Deep Compression), affine linear quantization `r = S(q - Z)`, and integer-only quantized matrix multiplication and fully-connected layers.
- **Lecture 6 (`lec-06.txt`):** Extends integer arithmetic to convolution, compares Post-Training Quantization (PTQ) granularities (per-tensor, per-channel, per-group), dynamic range calibration (Min-Max, KL divergence/entropy, MSE), Quantization-Aware Training (QAT with Straight-Through Estimator), Binary/Ternary networks (BNN, TTQ), and mixed-precision search (HAQ).

## First-Principles Causal Chain
1. Reducing bit-width from 32 bits to 8 or 4 bits exponentially shrinks the count of discrete representable levels (`2^b`).
2. Under per-tensor scaling, a single large outlier stretches the step size `S` across all channels, crushing normal values to zero and destroying signal information.
3. Tighter granularity (per-channel or per-group scales), MSE/KL clipping calibration, and QAT fake-quantization align discrete levels to the real data distribution while keeping integer MACs fast.

## Evidence Boundaries
Lectures 5 and 6 derive integer-only linear operators, PTQ/QAT, and HAQ mixed precision; per-tensor vs. per-group quantization MSE under outliers is reproduced deterministically in `labs/lab03_quantization_granularity_and_qat.py`.
