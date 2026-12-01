# Wave 3 · Pillar 9: Knowledge Distillation, Self-Distillation & NetAug Capacity Transfer

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `sample_support`
- **Status:** Evidence-pinned PhD-depth local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-09.txt` (84 slides) — SHA-256 `0d3e731c48702e05…`
- `analysis/lectures/lec-09.md` — SHA-256 `dcc83996a93da3c6…`
- `analysis/why-ladder/knowledge-distillation-capacity-transfer.json` — SHA-256 `26452224fcd5d565…`

## Scope & Local Evidence
Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 9 (`lec-09.txt`, 84 slides, and `analysis/lectures/lec-09.md`).
- Covers logit-based and feature-based Knowledge Distillation, Born-Again self-distillation, distillation for object detection, semantic segmentation, and LLM/VLM compression, plus **NetAug** (network augmentation for tiny models).

## Mathematical Derivations & Hardware Equations
1. **Temperature-Scaled Soft Targets (Dark Knowledge):**
   - Softened probability at temperature `T > 1`: `p_i(T) = exp(z_i / T) / Σ_j exp(z_j / T)`.
   - Combined distillation objective:
     `L = (1 - λ) CE(y, p_S(1)) + λ T^2 KL(p_T(T) || p_S(T))`.
   - The `T^2` factor restores gradient magnitude because `∂p_i(T)/∂z_i` scales as `1/T`.
   - In the high-`T` limit (`T >> |z|`), KL distillation reduces to matching zero-mean logits `||z_T - z_S||_2^2`, exposing rich inter-class similarity ratios erased by one-hot labels.
2. **NetAug (Reverse Dropout for Tiny Models):**
   - Tiny models suffer from *underfitting* rather than overfitting; traditional data augmentation or dropout hurts them.
   - NetAug embeds the tiny target model inside wider auxiliary supernetworks during training (`L_total = L_tiny + α L_aug_wide`), transferring extra gradient capacity without adding a single FLOP or byte at test time.

## Evidence Boundaries
Lecture 9 establishes logit/feature distillation across vision and LLMs plus NetAug; temperature-scaled soft-target entropy gain and NetAug zero-test-overhead capacity boost are verified in `labs/lab09_knowledge_distillation_and_netaug.py`.
