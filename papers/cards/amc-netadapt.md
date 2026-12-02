# AMC (AutoML for Model Compression) & NetAdapt

- **Year / Venue:** 2018 · ECCV · MIT 6.5940 Lec 4
- **Theme:** `model_compression_and_precision` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Mobile CPUs & GPUs
- **Linked MML Packet:** [`mml/pruning-and-hardware-sparsity.json`](../../mml/pruning-and-hardware-sparsity.json)
- **Linked Zero-GPU Lab:** `labs/lab02_pruning_and_hardware_sparsity.py`
- **Feeds North-Star Product(s):** [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Replaces uniform per-layer pruning ratios with automated RL (AMC) or direct hardware-latency feedback loops (NetAdapt) under hard resource budgets.

## Verified / Structural Leverage

Preserves accuracy by keeping sensitive bottleneck layers wider while aggressively pruning redundant layers.

## Honest Failure Mode & Boundary

Requires iterative latency measurements or lookup tables and fine-tuning recovery epochs.
