# Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference

- **Year / Venue:** 2018 · CVPR · MIT 6.5940 Lec 5-6
- **Theme:** `model_compression_and_precision` · **Fundamental Limit:** `information`
- **Hardware Target:** Edge CPUs, DSPs, NPUs, Integer Tensor Cores
- **Linked MML Packet:** [`mml/quantization-granularity-and-qat.json`](../../mml/quantization-granularity-and-qat.json)
- **Linked Zero-GPU Lab:** `labs/lab03_quantization_granularity_and_qat.py`
- **Feeds North-Star Product(s):** [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md), [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Affine mapping r = S(q - Z) with offline fixed-point rescaling M = S_X S_W / S_Y ≈ 2^-n M_0 and Straight-Through Estimator QAT.

## Verified / Structural Leverage

Zero floating-point ops at runtime; per-group G=16 INT4 cuts 50×-outlier MSE 3.5× vs per-tensor (Lab 03).

## Honest Failure Mode & Boundary

Per-tensor quantization collapses when extreme outlier channels stretch dynamic range.
