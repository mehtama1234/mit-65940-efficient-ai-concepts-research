# FlashAttention & FlashAttention-2/3: Fast and Memory-Efficient Exact Attention with IO-Awareness

- **Year / Venue:** 2022-2024 · NeurIPS / ICLR · MIT 6.5940 Lab 1
- **Theme:** `hardware_roofline_and_io_aware_execution` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Data-center & consumer GPUs (SRAM vs HBM)
- **Linked MML Packet:** [`mml/roofline-io-aware-gpu-execution.json`](../../mml/roofline-io-aware-gpu-execution.json)
- **Linked Zero-GPU Lab:** `labs/lab01_roofline_io_aware_gpu_execution.py`
- **Feeds North-Star Product(s):** [`01-regime-aware-serving-plane`](../../vision/products/01-regime-aware-serving-plane.md), [`05-cluster-and-peft-autopilot`](../../vision/products/05-cluster-and-peft-autopilot.md)

## Core Mechanism

Tiles Q/K/V into fast on-chip SRAM with online softmax rescaling (m_new, l_new) so the N×N attention matrix is never materialized in off-chip HBM.

## Verified / Structural Leverage

17.0× less HBM attention traffic at seq=4096 (Lab 01); exact mathematical equivalence.

## Honest Failure Mode & Boundary

Minimal benefit on tiny sequences where N×N already fits in cache; requires hardware-specific warp/TMA tuning per GPU architecture.
