# TinyEngine: Memory-Efficient Ahead-of-Time Codegen for Microcontrollers

- **Year / Venue:** 2020-2021 · NeurIPS / MIT 6.5940 Lec 11
- **Theme:** `hardware_roofline_and_io_aware_execution` · **Fundamental Limit:** `boundary_constraint`
- **Hardware Target:** ARM Cortex-M microcontrollers (<=256 KB SRAM)
- **Linked MML Packet:** [`mml/roofline-io-aware-gpu-execution.json`](../../mml/roofline-io-aware-gpu-execution.json)
- **Linked Zero-GPU Lab:** `labs/lab01_roofline_io_aware_gpu_execution.py`
- **Feeds North-Star Product(s):** [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Replaces generic runtime graph interpreters with model-specific AOT C/SIMD codegen, loop tiling/unrolling, and in-place depthwise convolution.

## Verified / Structural Leverage

Eliminates interpreter metadata and halves depthwise activation buffers via single-channel in-place overwrites.

## Honest Failure Mode & Boundary

Cannot dynamically load arbitrary unknown model graphs at runtime without recompilation.
