# PagedAttention (vLLM) & RadixAttention (SGLang)

- **Year / Venue:** 2023-2025 · SOSP / NeurIPS · MIT 6.5940 Lec 13
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Production LLM Serving Clusters
- **Linked MML Packet:** [`mml/llm-outlier-quantization-and-kv-paging.json`](../../mml/llm-outlier-quantization-and-kv-paging.json)
- **Linked Zero-GPU Lab:** `labs/lab05_llm_outlier_quantization_and_kv_paging.py`
- **Feeds North-Star Product(s):** [`01-regime-aware-serving-plane`](../../vision/products/01-regime-aware-serving-plane.md)

## Core Mechanism

Virtualizes KV cache into small non-contiguous blocks with copy-on-write prefix sharing (Radix tree) and iteration-level continuous batching.

## Verified / Structural Leverage

Cuts KV memory waste from 64.65% to 1.11%, yielding 2.8× higher concurrent batch capacity (Lab 05).

## Honest Failure Mode & Boundary

Adds small block-table indirection; prefix sharing yields zero gain if every prompt is completely unique.
