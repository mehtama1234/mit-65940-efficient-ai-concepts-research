# LoRA & QLoRA: Low-Rank Adaptation & 4-Bit Quantized Fine-Tuning

- **Year / Venue:** 2021 / 2023 · ICLR / NeurIPS · MIT 6.5940 Lec 14
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `sample_support`
- **Hardware Target:** Single 24-80 GB GPUs
- **Linked MML Packet:** [`mml/llm-post-training-and-peft-adaptation.json`](../../mml/llm-post-training-and-peft-adaptation.json)
- **Linked Zero-GPU Lab:** `labs/lab06_llm_post_training_and_peft_adaptation.py`
- **Feeds North-Star Product(s):** [`05-cluster-and-peft-autopilot`](../../vision/products/05-cluster-and-peft-autopilot.md)

## Core Mechanism

Freezes base weights (in 4-bit NormalFloat under QLoRA) and optimizes low-rank adapters ΔW = (α/r) B A that merge back into W with zero inference overhead.

## Verified / Structural Leverage

Cuts 32B training state 25.4× (512.0 GB → 20.2 GB, fitting a single 48 GB GPU in Lab 06).

## Honest Failure Mode & Boundary

Underfits massive new pretraining/language shifts compared to full-rank parameter updates.
