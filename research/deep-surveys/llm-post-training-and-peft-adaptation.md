# Wave 2 · Pillar 6: Memory-Efficient LLM Post-Training, LoRA/QLoRA & Multimodal Alignment

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `sample_support`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-14.txt` (88 slides) — SHA-256 `95811b0141e99d64…`
- `analysis/lectures/lec-14.md` — SHA-256 `c435b925c9d066a0…`
- `analysis/why-ladder/efficient-llm-post-training-peft.json` — SHA-256 `fb4b93400827c360…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lecture 14 (`lec-14.txt` and `analysis/lectures/lec-14.md`).
- **Lecture 14 (`lec-14.txt`):** Covers RLHF, RL workflows for reasoning LLMs, parameter-efficient fine-tuning (BitFit, LoRA, QLoRA), Visual Language Models (VILA, VILA for Science, VILA-U), and prompt engineering for LLMs and diffusion models.

## First-Principles Causal Chain
1. Full fine-tuning stores FP32 master weights, gradients, and two Adam optimizer moments (~16 bytes/parameter), overflowing single-GPU memory and risking overfitting on small domain datasets.
2. Freezing base weights (in 4-bit NormalFloat under QLoRA) and optimizing thin low-rank adapter matrices (`Delta W = A B`) slashes optimizer/gradient memory by 10x-100x.
3. After adaptation, `A B` folds directly into the frozen weights for zero extra inference latency, while enabling multi-tenant adapter sharing and efficient RL/multimodal post-training.

## Evidence Boundaries
Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA; full fine-tuning vs. LoRA/QLoRA training memory and trainable-parameter ratios are computed deterministically in `labs/lab06_llm_post_training_and_peft_adaptation.py`.
## Mathematical Derivations & Hardware Equations
1. **Full Fine-Tuning vs. LoRA vs. QLoRA Memory Breakdown (Lec 14):**
   - For a `P`-parameter model with AdamW in mixed precision:
     - **Full FT:** `2P` (FP16 weights) + `2P` (FP16 grads) + `4P` (FP32 master weights) + `8P` (FP32 Adam `m, v`) = **`16P` bytes** (`512 GB` for 32B!).
     - **LoRA (`r << d`):** Frozen base `2P` + trainable fraction `f ≈ 0.5%` at `16 f P` = **`~2.08P` bytes** (`~66.6 GB` for 32B).
     - **QLoRA (4-bit NF4 + double quantization):** Frozen base `~0.55P` + `16 f P` = **`~0.63P` bytes** (`~20.2 GB` for 32B — fits on a single 48 GB GPU!).
2. **Zero-Latency Adapter Merging:**
   - Forward pass: `h = W_0 x + (α / r) B (A x)`, where `A ∈ R^{r×d_in}` (Gaussian init) and `B ∈ R^{d_out×r}` (zero init so `ΔW = 0` at step 0).
   - Deployment merge: `W_merged = W_0 + (α / r) B A` — identical FLOPs and latency to the base model.
