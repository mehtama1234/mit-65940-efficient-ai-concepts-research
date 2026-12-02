# 2:4 N:M Structured Sparsity on Sparse Tensor Cores

- **Year / Venue:** 2020-2023 · NVIDIA / SparseGPT / Wanda · MIT 6.5940 Lec 4
- **Theme:** `model_compression_and_precision` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** NVIDIA Ampere / Hopper / Blackwell Sparse Tensor Cores
- **Linked MML Packet:** [`mml/pruning-and-hardware-sparsity.json`](../../mml/pruning-and-hardware-sparsity.json)
- **Linked Zero-GPU Lab:** `labs/lab02_pruning_and_hardware_sparsity.py`
- **Feeds North-Star Product(s):** [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md)

## Core Mechanism

Enforces at most 2 non-zero weights in every contiguous group of 4 with 2-bit index masks for hardware 2× sparse MMA.

## Verified / Structural Leverage

Cuts FP16 weight footprint 32 MB → 18 MB and achieves ~1.72× effective speedup (Lab 02).

## Honest Failure Mode & Boundary

Often trails 4-bit quantization (AWQ/NVFP4) in LLM accuracy unless paired with costly recovery fine-tuning.
