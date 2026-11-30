# Memory-Efficient LLM Post-Training, Low-Rank Adaptation & Alignment

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:efficient-llm-post-training-peft`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-14.txt`
- **SHA-256:** `95811b0141e99d642dd40c6de929da73522204c86b9cae0ab14ef93018c80b7c`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Freezing the base model weights (often in 4-bit with QLoRA) and training tiny low-rank adapter matrices (LoRA) or bias-only updates (BitFit) during SFT, RLHF, and reasoning post-training.
2. **Why it helps:** Updating only low-rank adapter matrices cuts optimizer state and gradient memory by 10x to 100x while keeping base weights intact and mergeable at zero inference latency overhead.
3. **Why that matters (`sample_support` limit):** Full fine-tuning requires storing FP32 weights, gradients, and two Adam moments (~16 bytes per parameter), so adapting a large model on limited domain data fails both memory limits and overfitting.
4. **Simple picture:** Picture clipping a thin transparent tracing sheet over a printed map to draw new bike lanes instead of reprinting the entire wall-sized atlas from scratch.
5. **Disproof test:** If a domain adaptation task requires rewriting dense world knowledge across the entire model and rank-64 LoRA trails full fine-tuning even at equal compute, then low-rank updates lack sufficient capacity for that shift.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `freeze`, `sheet`, `small`, `change`, `merge`, `memory`
- **Question & purpose:** How can you specialize a giant language model on a single GPU without paying to store full training updates for billions of weights?
- **Plain answer:** Full training must track huge optimizer tables for every single weight, overflowing GPU memory. Instead, you freeze the giant base model and train a small side sheet of low-rank changes. When training ends, you merge that small sheet back into the base weights with zero slowdown.
- **Answer-changing condition:** If you are teaching a brand-new language or massive new knowledge base rather than a focused skill, a small low-rank sheet may underfit compared to full weight updates.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Editing a giant shared spreadsheet by keeping a small log of cell deltas instead of duplicating the entire 10-gigabyte workbook for every team.
- **What the analogy does NOT preserve:** Spreadsheet deltas edit isolated cells directly, whereas LoRA constrains weight updates to a low-rank product of two thin matrices (A times B) across every entry of a layer.
- **Unfamiliar transfer puzzle:** A hospital wants to adapt an open 32B model for 20 different clinical departments on one 48 GB GPU without storing 20 separate 64 GB checkpoints. What adaptation strategy solves both training memory and multi-tenant storage?
- **Same mechanism:** Both cases hit sample_support and memory capacity: freezing a 4-bit base model (QLoRA) and training tiny per-department LoRA adapters fits on one GPU and stores 20 adapters in megabytes.

### Transfer Rubric

- **Strong:** Recommends QLoRA (4-bit frozen base model + low-rank LoRA adapters) so training fits in 48 GB and all 20 departments share one base checkpoint with tiny swappable adapters.
- **Partial:** Suggests LoRA or fine-tuning only the last layer, without noting quantized base storage (QLoRA) or zero-overhead merging/multi-adapter sharing.
- **Misconception:** Assumes you must shrink the 32B model to 3B first because a 32B model cannot be fine-tuned on a 48 GB GPU.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **LoRA (Low-Rank Adaptation)** | Freezing base weights and training a small low-rank side sheet that merges back cleanly |
| **QLoRA (Quantized LoRA)** | Storing the frozen base model in 4-bit precision while training higher-precision LoRA adapters |
| **RLHF / Reasoning RL Post-Training** | Refining model behavior after pretraining using human preferences or verifiable reasoning rewards |

### Evidence Boundaries

- **Boundaries:** Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA multimodal post-training.
- **Verification script:** `none`
- **Source spans:**
  - Lec14 Slides 9-48: RLHF, RL Workflow for Reasoning LLMs, BitFit, LoRA, QLoRA
  - Lec14 Slides 49-81: VILA Visual Language Model, VILA-U, Prompt Engineering
