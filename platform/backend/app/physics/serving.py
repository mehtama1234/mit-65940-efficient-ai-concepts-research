"""PagedAttention KV-cache fragmentation, DuoAttention head splitting, and PD/Speculation serving physics (Labs 05, 07)."""
from __future__ import annotations

import random

from app.config import get_hardware


def simulate_kv_paging(num_requests: int = 64, max_seq: int = 2048, block_size: int = 16, seed: int = 65940) -> dict:
    rng = random.Random(seed)
    lengths = [rng.randint(64, int(max_seq * 0.7)) for _ in range(num_requests)]
    used = sum(lengths)
    contig = num_requests * max_seq
    paged = sum(((l + block_size - 1) // block_size) * block_size for l in lengths)
    contig_waste = round(100.0 * (contig - used) / contig, 2)
    paged_waste = round(100.0 * (paged - used) / paged, 2)
    return {
        "num_requests": num_requests,
        "max_seq": max_seq,
        "block_size": block_size,
        "contiguous_waste_pct": contig_waste,
        "paged_waste_pct": paged_waste,
        "batch_capacity_gain_x": round(contig / max(paged, 1), 2),
        "sample_requests": [
            {"id": i + 1, "used_tokens": l, "contig_reserved": max_seq, "paged_reserved": ((l + block_size - 1) // block_size) * block_size}
            for i, l in enumerate(lengths[:24])
        ],
    }


def duo_attention_kv(context_tokens: int = 131072, retrieval_ratio: float = 0.25, sink_tokens: int = 4, window: int = 1020) -> dict:
    layers, kv_heads, head_dim = 32, 8, 128
    bpt = 2 * 2 * head_dim
    full_gb = (context_tokens * layers * kv_heads * bpt) / (1024 ** 3)
    eff_tokens = retrieval_ratio * context_tokens + (1.0 - retrieval_ratio) * (sink_tokens + window)
    duo_gb = (eff_tokens * layers * kv_heads * bpt) / (1024 ** 3)
    return {
        "context_tokens": context_tokens,
        "retrieval_ratio": retrieval_ratio,
        "full_kv_gb": round(full_gb, 2),
        "duo_kv_gb": round(duo_gb, 2),
        "reduction_x": round(full_gb / max(duo_gb, 1e-9), 2),
    }


def evaluate_step_latency(
    hardware_id: str,
    concurrency: int,
    prompt_len: int,
    speculation_on: bool,
    pd_disaggregated: bool,
    prefix_hit_rate: float = 0.35,
) -> dict:
    hw = get_hardware(hardware_id)
    bw = hw["hbm_bw_tb_s"]
    b_off = hw["b_spec_off"]
    # Effective prefill TTFT (ms)
    eff_prompt = prompt_len * (1.0 - 0.7 * prefix_hit_rate)
    base_ttft = (eff_prompt * 18.0) / (hw["peak_fp16_tflops"] * 0.65)
    # Co-located interference grows with concurrency and prompt length
    interference_ms = 0.0 if pd_disaggregated else (0.45 * concurrency * (prompt_len / 1024.0))
    kv_transfer_ms = (prompt_len * 0.0022) if pd_disaggregated else 0.0
    ttft_ms = base_ttft + kv_transfer_ms + (0.0 if pd_disaggregated else 0.25 * concurrency)

    # Decode TPOT (ms/token): memory-bound at low batch, compute-bound at high batch
    base_tpot = (35.0 / bw) * (1.0 + 0.025 * concurrency)
    if speculation_on:
        if concurrency < b_off:
            # Memory-bound win: ~1.85x faster at B=1 tapering smoothly to 1.0x near b_off
            gain = 1.0 + 0.85 * max(0.0, (b_off - concurrency) / b_off)
            tpot_ms = base_tpot / gain
        else:
            # Compute-saturated penalty (0.55x -> 1.8x slower!)
            tpot_ms = base_tpot * 1.75
    else:
        tpot_ms = base_tpot
    tpot_ms += interference_ms
    return {
        "ttft_ms": round(ttft_ms, 1),
        "tpot_ms": round(tpot_ms, 1),
        "kv_transfer_ms": round(kv_transfer_ms, 2),
    }
