# mit-65940-efficient-ai-concepts-research — How can you specialize a giant language model on one GPU without storing updates for billions of weights?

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

---

# How can you specialize a giant language model on one GPU without storing updates for billions of weights?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** freeze, sheet, small, change, merge, memory

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does full fine-tuning overflow single-GPU memory, and how do frozen base weights plus thin side sheets adapt giant models cleanly?

Full fine-tuning must track huge optimizer tables for every single weight, quickly overflowing GPU memory. Freezing the giant base model and training a small side sheet of low-rank changes cuts training memory tenfold. When training ends, you merge that small sheet back in with zero slowdown, unless a brand-new language demands rewriting every weight.

## 5-Rung Why-Ladder (Fundamental Limit: `sample_support`)
1. **What changed:** Freezing pretrained base weights (often quantized to 4-bit in QLoRA) and optimizing thin low-rank adapter matrices (`Delta W = A B`) or bias updates (BitFit) across SFT, RLHF, reasoning RL, and multimodal VILA post-training.
2. **Why it helps:** Updating only low-rank adapters cuts gradient and Adam optimizer state memory by 10x to 100x while preserving pretrained representations and merging back at zero inference latency.
3. **Why that matters:** Full fine-tuning requires ~16 bytes per parameter for FP32 weights, gradients, and Adam moments, exceeding single-GPU memory and overfitting limited domain datasets.
4. **Simple picture:** Picture clipping a thin transparent tracing sheet over a printed wall atlas to draw new bike lanes instead of reprinting the entire atlas from scratch for every neighborhood.
5. **What would disprove it:** If a domain shift requires injecting dense new world knowledge and rank-64 LoRA trails full fine-tuning at equal compute, then low-rank updates lack sufficient capacity for that shift.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Editing a huge shared company spreadsheet by keeping a lightweight log of cell deltas per team instead of duplicating the entire 10-gigabyte workbook twenty times.
- **Where the analogy breaks:** Spreadsheet logs edit isolated cells directly, whereas LoRA constrains weight updates to a low-rank product of two thin matrices (A times B) applied across the full layer.
- **Boundary / counterexample:** When pretraining on trillions of tokens or learning an entirely new language/modality from scratch, low-rank adapters can underfit compared to full-rank weight updates.
- **Transfer puzzle:** A hospital wants to specialize a 32B open model for 20 clinical departments on one 48 GB GPU without storing twenty 64 GB model copies. *Predict why full fine-tuning fails on 48 GB and name the adaptation approach that solves both GPU training memory and 20-department storage.*
  - *Strong answer:* Calculates that full fine-tuning needs hundreds of GB for weights/gradients/Adam states; recommends QLoRA (4-bit frozen base + small per-department LoRA adapters) fitting on 48 GB with megabyte-scale swappable adapters.
  - *Common misconception:* Assumes a 32B model cannot be adapted on a 48 GB GPU and forces shrinking to a 3B model first.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **LoRA (Low-Rank Adaptation)** (Freezing base weights and training a small low-rank side sheet that merges cleanly), **QLoRA (4-Bit Frozen Base + LoRA)** (Storing the frozen base in 4-bit memory while training higher-precision adapters), **RLHF / Reasoning RL & VILA** (Post-training alignment with human preferences, verifiable reasoning rewards, or multimodal vision inputs)
- **Source:** `research/deep-surveys/llm-post-training-and-peft-adaptation.md` (SHA-256: `bf85367f0e64f11f…`)
- **What proof does not establish:** Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA; optimal LoRA rank and target modules remain task-dependent.
