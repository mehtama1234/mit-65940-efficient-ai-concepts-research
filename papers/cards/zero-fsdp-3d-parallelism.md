# ZeRO / FSDP, Megatron 3D Parallelism & Ring/Recursive-Halving All-Reduce

- **Year / Venue:** 2020-2024 · SC / VLDB · MIT 6.5940 Lec 19
- **Theme:** `distributed_training_and_production_serving` · **Fundamental Limit:** `feedback_or_delay`
- **Hardware Target:** Multi-Node GPU Training Clusters
- **Linked MML Packet:** [`mml/distributed-training-and-zero-fsdp.json`](../../mml/distributed-training-and-zero-fsdp.json)
- **Linked Zero-GPU Lab:** `labs/lab11_distributed_training_and_zero_fsdp.py`
- **Feeds North-Star Product(s):** [`05-cluster-and-peft-autopilot`](../../vision/products/05-cluster-and-peft-autopilot.md)

## Core Mechanism

Shards optimizer/gradient/weight state linearly across N GPUs (16P/N), pins TP inside NVLink, pipelines across nodes with m >> p microbatches, and uses bandwidth-optimal Ring All-Reduce.

## Verified / Structural Leverage

64× per-GPU state reduction (1120 GB → 17.5 GB), 65.02× Ring vs PS bandwidth edge, 12.73% bubble at m=48 (Lab 11).

## Honest Failure Mode & Boundary

Cross-node Ethernet Tensor Parallelism or tiny microbatch counts collapse cluster utilization.
