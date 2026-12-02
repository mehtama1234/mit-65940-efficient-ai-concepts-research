# DeepEP (MoE All-to-All), DeepSeek-V3 Block-FP8 & NVIDIA NVFP4 Pretraining

- **Year / Venue:** 2025-2026 · DeepSeek / NVIDIA Blackwell · Frontier Atlas
- **Theme:** `distributed_training_and_production_serving` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Hopper / Blackwell Multi-Node Clusters
- **Linked MML Packet:** [`mml/distributed-training-and-zero-fsdp.json`](../../mml/distributed-training-and-zero-fsdp.json)
- **Linked Zero-GPU Lab:** `labs/lab11_distributed_training_and_zero_fsdp.py`
- **Feeds North-Star Product(s):** [`05-cluster-and-peft-autopilot`](../../vision/products/05-cluster-and-peft-autopilot.md), [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md)

## Core Mechanism

Overlapped All-to-All Expert Parallelism kernels (DeepEP), selective 128×128 block-scaled FP8 pretraining, and 16-element microscaling NVFP4 (vs 32-element MXFP4).

## Verified / Structural Leverage

Halves pretraining compute/memory in FP8; NVFP4 narrows pretraining loss gap to ~1.5% over BF16 vs ~2.5% for MXFP4.

## Honest Failure Mode & Boundary

Native FP4 pretraining remains research-grade in 2026; MoE hot-expert skew causes straggler stalls at low batch.
