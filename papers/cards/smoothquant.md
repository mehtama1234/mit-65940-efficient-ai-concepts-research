# SmoothQuant: Accurate and Efficient Post-Training Quantization for Large Language Models

- **Year / Venue:** 2023 · ICML · MIT 6.5940 Lec 13
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `information`
- **Hardware Target:** INT8/FP8 Tensor Core GPUs
- **Linked MML Packet:** [`mml/llm-outlier-quantization-and-kv-paging.json`](../../mml/llm-outlier-quantization-and-kv-paging.json)
- **Linked Zero-GPU Lab:** `labs/lab05_llm_outlier_quantization_and_kv_paging.py`
- **Feeds North-Star Product(s):** [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md), [`01-regime-aware-serving-plane`](../../vision/products/01-regime-aware-serving-plane.md)

## Core Mechanism

Migrates activation outlier difficulty onto weights via mathematically equivalent diagonal scaling s_j = max(|X_j|)^α / max(|W_j|)^(1-α).

## Verified / Structural Leverage

Cuts 50×-outlier INT4 MSE by 28.8× vs naive uniform quantization (Lab 05); folds into LayerNorm at zero cost.

## Honest Failure Mode & Boundary

Static offline calibration scales can drift under severe out-of-distribution activation spikes.
