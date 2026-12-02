# DistServe (PD Disaggregation), EAGLE-3 & DFlash Speculative Decoding

- **Year / Venue:** 2024-2026 · OSDI 24 / NeurIPS 25 / ICML 26 · Frontier Atlas
- **Theme:** `distributed_training_and_production_serving` · **Fundamental Limit:** `incentive_or_proxy_gap`
- **Hardware Target:** High-RPS Serving Fleets & Local Single-User GPUs
- **Linked MML Packet:** [`mml/llm-outlier-quantization-and-kv-paging.json`](../../mml/llm-outlier-quantization-and-kv-paging.json)
- **Linked Zero-GPU Lab:** `labs/lab05_llm_outlier_quantization_and_kv_paging.py`
- **Feeds North-Star Product(s):** [`01-regime-aware-serving-plane`](../../vision/products/01-regime-aware-serving-plane.md)

## Core Mechanism

Splits compute-bound prefill from memory-bound decode onto separate GPU pools (DistServe/Dynamo/SGLang) and verifies multi-token drafts in parallel (MTP/EAGLE-3/DFlash).

## Verified / Structural Leverage

1.5×-4× lossless single-user decode speedup; smooths P99 TTFT/TPOT tails under mixed traffic.

## Honest Failure Mode & Boundary

Speculation drops to 0.5×-0.6× at concurrency >= 32 (compute saturation); PD splitting adds pure KV-network overhead on small single-replica clusters.
