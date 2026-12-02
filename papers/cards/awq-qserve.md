# AWQ (Activation-Aware Weight Quantization) & QServe (W4A8KV4)

- **Year / Venue:** 2024 · MLSys · MIT 6.5940 Lec 13
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `information`
- **Hardware Target:** Cloud GPUs & Edge Laptops (TinyChat)
- **Linked MML Packet:** [`mml/llm-outlier-quantization-and-kv-paging.json`](../../mml/llm-outlier-quantization-and-kv-paging.json)
- **Linked Zero-GPU Lab:** `labs/lab05_llm_outlier_quantization_and_kv_paging.py`
- **Feeds North-Star Product(s):** [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md), [`01-regime-aware-serving-plane`](../../vision/products/01-regime-aware-serving-plane.md)

## Core Mechanism

Identifies the ~1% salient weight channels via input activation magnitude and scales them up before 4-bit rounding; QServe fuses W4A8KV4 serving kernels.

## Verified / Structural Leverage

Near-FP16 perplexity at 4-bit weights with 3×+ decode memory-bandwidth reduction and zero mixed-precision stalls.

## Honest Failure Mode & Boundary

Weight-only W4A16 loses speedup at high batch sizes where GEMMs turn compute-bound (requiring W4A8/FP8/FP4).
