# How can you specialize a giant language model on one GPU without storing updates for billions of weights? — Clean Companion Writeup

> **Domain:** `mit-65940-efficient-ai-concepts-research` · **Fundamental Limit:** `sample_support` · **Status:** `draft_awaiting_meaning_review`

## 1. Plain-Language Takeaway
**Puzzle:** Why does full fine-tuning overflow single-GPU memory, and how do frozen base weights plus thin side sheets adapt giant models cleanly?

Full fine-tuning must track huge optimizer tables for every single weight, quickly overflowing GPU memory. Freezing the giant base model and training a small side sheet of low-rank changes cuts training memory tenfold. When training ends, you merge that small sheet back in with zero slowdown, unless a brand-new language demands rewriting every weight.

## 2. 5-Rung Why-Ladder
1. **What changed:** Freezing pretrained base weights (often quantized to 4-bit in QLoRA) and optimizing thin low-rank adapter matrices (`Delta W = A B`) or bias updates (BitFit) across SFT, RLHF, reasoning RL, and multimodal VILA post-training.
2. **Why it helps:** Updating only low-rank adapters cuts gradient and Adam optimizer state memory by 10x to 100x while preserving pretrained representations and merging back at zero inference latency.
3. **Why that matters:** Full fine-tuning requires ~16 bytes per parameter for FP32 weights, gradients, and Adam moments, exceeding single-GPU memory and overfitting limited domain datasets.
4. **Simple picture:** Picture clipping a thin transparent tracing sheet over a printed wall atlas to draw new bike lanes instead of reprinting the entire atlas from scratch for every neighborhood.
5. **What would disprove it:** If a domain shift requires injecting dense new world knowledge and rank-64 LoRA trails full fine-tuning at equal compute, then low-rank updates lack sufficient capacity for that shift.

## 3. Analogy & Where It Breaks
- **Familiar example:** Editing a huge shared company spreadsheet by keeping a lightweight log of cell deltas per team instead of duplicating the entire 10-gigabyte workbook twenty times.
- **Where it breaks:** Spreadsheet logs edit isolated cells directly, whereas LoRA constrains weight updates to a low-rank product of two thin matrices (A times B) applied across the full layer.

## 4. Active-Recall Transfer Check
- **Scenario:** A hospital wants to specialize a 32B open model for 20 clinical departments on one 48 GB GPU without storing twenty 64 GB model copies.
- **Question:** *Predict why full fine-tuning fails on 48 GB and name the adaptation approach that solves both GPU training memory and 20-department storage.*
- **Strong answer:** Calculates that full fine-tuning needs hundreds of GB for weights/gradients/Adam states; recommends QLoRA (4-bit frozen base + small per-department LoRA adapters) fitting on 48 GB with megabyte-scale swappable adapters.
- **Common misconception:** Assumes a 32B model cannot be adapted on a 48 GB GPU and forces shrinking to a 3B model first.
