# Soft Teacher Scores and Auxiliary Training Width Transfer Extra Capacity Into Tiny Models Without Test-Time Cost

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `sample_support`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why do hard one-hot class labels starve small models of learning signal, and why does embedding a tiny network inside wider auxiliary networks during training boost accuracy with zero test-time operations?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-09.txt` (84 slides) — SHA-256 `0d3e731c48702e05…`
- `analysis/lectures/lec-09.md` — SHA-256 `dcc83996a93da3c6…`
- `analysis/why-ladder/knowledge-student copying-capacity-transfer.json` — SHA-256 `26452224fcd5d565…`

## Scope & Local Evidence

Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 9 (`raw-material/slides/text/lec-09.txt`, 84 slides, and `analysis/lectures/lec-09.md`).

- Covers logit-based and feature-based teacher-to-student transfer, Born-Again self-transfer, capacity transfer for object detection, semantic segmentation, and language/vision-language compression, plus **NetAug** (network augmentation for tiny models).

## First-Principles Causal Chain

1. One-hot ground-truth labels put 100% of probability mass on one class and zero everywhere else, erasing all information about which wrong classes resemble the target.
2. Raising teacher softmax temperature `T` softens peaked predictions so near-miss cousin classes carry rich relative similarity signal (`44.07%` cousin mass at `T = 4` vs. `0%` in hard labels).
3. Meanwhile, tiny models suffer from *underfitting* rather than overfitting; embedding the tiny model inside wider auxiliary supernetworks during training (`NetAug`) supplies extra gradient capacity during training and drops away completely at test time (`0.0%` extra operations).

## Mathematical Derivations & Hardware Equations

1. **Temperature-Scaled Soft Targets (Dark Signal):**
   - Softened probability at temperature `T > 1`: `p_i(T) = exp(z_i / T) / Σ_j exp(z_j / T)`.
   - Combined transfer objective:
     `L = (1 - λ) CE(y, p_S(1)) + λ T^2 distribution-drift(p_T(T) || p_S(T))`.
   - The `T^2` factor restores gradient magnitude because `∂p_i(T)/∂z_i` scales as `1/T`.
   - In the high-`T` limit (`T >> |z|`), distribution-drift matching reduces to matching zero-mean raw choice scores `||z_T - z_S||_2^2`, exposing rich inter-class similarity ratios erased by one-hot labels (`0.504` bits at `T = 1` → `1.798` bits at `T = 4`).
2. **NetAug (Reverse Dropout for Tiny Models):**
   - Tiny models suffer from *underfitting* rather than overfitting; traditional data augmentation or dropout hurts them.
   - NetAug embeds the tiny target model inside wider auxiliary supernetworks during training (`L_total = L_tiny + α L_aug_wide`), transferring extra gradient capacity without adding a single math operation or byte at test time.

## Evidence Boundaries

Lecture 9 establishes logit and feature transfer across vision and language models plus NetAug. Temperature-scaled soft-target entropy gain (`0.504` → `1.798` bits, `44.07%` near-miss cousin mass) and NetAug zero test-time overhead (`0.0%`) are verified in `labs/lab09_knowledge_distillation_and_netaug.py`.
