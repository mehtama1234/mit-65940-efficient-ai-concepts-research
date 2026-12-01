#!/usr/bin/env python3
"""Lab 07: Long-Context KV-Cache Savings under StreamingLLM & DuoAttention (Zero-GPU)."""
from __future__ import annotations


def simulate() -> dict:
    # 128k context, 32 layers, 8 KV heads (GQA), head_dim=128, FP16 (2 bytes), K+V (2)
    seq_len = 131072
    layers, kv_heads, head_dim = 32, 8, 128
    bytes_per_token_per_head = 2 * 2 * head_dim  # K & V in FP16
    full_kv_gb = (seq_len * layers * kv_heads * bytes_per_token_per_head) / (1024 ** 3)

    # DuoAttention: 25% retrieval heads keep full 128k, 75% streaming heads keep 4 sink + 1020 window = 1024 tokens
    retrieval_frac = 0.25
    streaming_window = 1024
    eff_tokens = retrieval_frac * seq_len + (1.0 - retrieval_frac) * streaming_window
    duo_kv_gb = (eff_tokens * layers * kv_heads * bytes_per_token_per_head) / (1024 ** 3)
    return {
        "lab_id": "lab07_long_context_attention_sinks_and_lserve",
        "topic": "Long-Context Attention Sinks (StreamingLLM), DuoAttention & LServe",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "context_tokens": seq_len,
            "full_dense_kv_gb": round(full_kv_gb, 2),
            "duoattention_25pct_retrieval_kv_gb": round(duo_kv_gb, 2),
            "kv_memory_and_bandwidth_reduction_x": round(full_kv_gb / duo_kv_gb, 2),
            "sink_tokens_pinned": 4,
        },
        "takeaway": f"At 128k context, separating 25% retrieval heads from 75% sink+window streaming heads cuts KV-cache HBM footprint and decode reads {round(full_kv_gb / duo_kv_gb, 2)}x ({round(full_kv_gb,2)} GB -> {round(duo_kv_gb,2)} GB).",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
