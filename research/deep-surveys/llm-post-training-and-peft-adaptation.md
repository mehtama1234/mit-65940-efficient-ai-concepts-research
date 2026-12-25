# Freezing 4-Bit Base Weights and Training Thin Low-Rank Adapters Fits 32B Model Adaptation on One GPU

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `sample_support`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does adapting a 32-billion-parameter language model require 512 GB of memory when updating all weights, and how can a single 48 GB GPU run the same adaptation with zero extra inference delay?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-14.txt` (88 slides) — SHA-256 `95811b0141e99d64…`
- `analysis/lectures/lec-14.md` — SHA-256 `c435b925c9d066a0…`
- `analysis/why-ladder/efficient-llm-post-training-peft.json` — SHA-256 `fb4b93400827c360…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lecture 14 (`raw-material/slides/text/lec-14.txt` and `analysis/lectures/lec-14.md`).

- **Lecture 14 (`raw-material/slides/text/lec-14.txt`):** Covers human-preference alignment (RLHF), reinforcement learning workflows for reasoning models, parameter-efficient adapter training (BitFit, LoRA, QLoRA), vision-language models (VILA, VILA for Science, VILA-U), and prompt design for language and image-generation models.

## First-Principles Causal Chain

1. Updating every weight during post-training stores 32-bit master weights, gradients, and two Adam optimizer states (16 bytes per parameter), overflowing single-GPU memory and risking overfitting on small domain datasets.
2. Freezing base weights (packed into 4-bit NormalFloat under QLoRA) and optimizing thin low-rank adapter matrices (`Delta W = A B`) slashes optimizer and gradient memory by `10×–100×`.
3. After adaptation, `A B` folds directly into the frozen base weights for zero extra inference delay, while enabling multi-tenant adapter sharing and efficient reasoning and multimodal post-training.

## Evidence Boundaries

Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA. Full-model updating versus LoRA and QLoRA training memory (`512.0 GB` → `66.6 GB` → `20.2 GB`, `25.4×` reduction) is computed deterministically in `labs/lab06_llm_post_training_and_peft_adaptation.py`.

## Mathematical Derivations & Hardware Equations

1. **Full Updating vs. LoRA vs. QLoRA Memory Breakdown (Lecture 14):**
   - For a `P`-parameter model with AdamW in mixed precision:
     - **Full Weight Updating:** `2P` (16-bit weights) + `2P` (16-bit grads) + `4P` (32-bit master weights) + `8P` (32-bit Adam `m, v`) = **`16P` bytes** (`512.0 GB` for 32B).
     - **LoRA (`r << d`):** Frozen base `2P` + trainable fraction `f ≈ 0.5%` at `16 f P` = **`~2.08P` bytes** (`66.6 GB` for 32B).
     - **QLoRA (4-bit NF4 + double-packed scales):** Frozen base `~0.55P` + `16 f P` = **`~0.63P` bytes** (`20.2 GB` for 32B — fits comfortably on a single 48 GB GPU, `25.4×` smaller than full updating).
2. **Zero-Delay Adapter Merging:**
   - Forward pass: `h = W_0 x + (α / r) B (A x)`, where `A ∈ R^{r×d_in}` (random normal init) and `B ∈ R^{d_out×r}` (zero init so `ΔW = 0` at step 0).
   - Deployment merge: `W_merged = W_0 + (α / r) B A` — identical math operations and wait time to the base model.
