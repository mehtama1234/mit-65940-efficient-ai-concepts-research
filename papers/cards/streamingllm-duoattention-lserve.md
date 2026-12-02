# StreamingLLM, DuoAttention & LServe: Unified Long-Context Serving

- **Year / Venue:** 2024-2025 · ICLR / MLSys · MIT 6.5940 Lec 15
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Long-Context Serving GPUs (100k-1M tokens)
- **Linked MML Packet:** [`mml/long-context-attention-sinks-and-lserve.json`](../../mml/long-context-attention-sinks-and-lserve.json)
- **Linked Zero-GPU Lab:** `labs/lab07_long_context_attention_sinks_and_lserve.py`
- **Feeds North-Star Product(s):** [`01-regime-aware-serving-plane`](../../vision/products/01-regime-aware-serving-plane.md)

## Core Mechanism

Pins opening softmax attention-sink tokens, separates retrieval heads from local streaming heads (DuoAttention), and pages sparse KV blocks hierarchically (LServe).

## Verified / Structural Leverage

Cuts 128k KV memory & bandwidth 3.91× (16.0 GB → 4.09 GB at 25% retrieval heads in Lab 07).

## Honest Failure Mode & Boundary

Tasks requiring every head simultaneously to perform dense global cross-referencing degrade if too few retrieval heads are kept.
