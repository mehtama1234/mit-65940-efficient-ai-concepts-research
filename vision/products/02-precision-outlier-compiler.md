# Product 02 (Flagship Wedge): Precision & Outlier Compiler (QuantOps)

- **Colliding Fundamental Limits:** `information × waiting_or_movement`
- **current leading Paper Stack:** outlier-smoothing rounding, AWQ, QServe (W4A8KV4), HAQ Mixed-Precision, SVDQuant (W4A4 + Low-Rank Branch), NVFP4/MXFP4, Integer-Only QAT/STE

## 1. The First-Principles Bottleneck

Teams quantize models blindly using perplexity alone, silently breaking multi-step reasoning, tool calling, or fine diffusion text—or leave 2×–4× memory bandwidth on the table by staying in BF16.

## 2. North-Star System Architecture & Wedge

An automated model-to-silicon precision compiler: ingests any FP16/BF16 LLM, VLM, or Diffusion checkpoint + target hardware spec (H100 / Blackwell / RTX 5090 / Apple Silicon) + domain task suite → profiles 50× activation outlier channels → selects per-layer outlier-smoothing rounding / AWQ / SVDQuant / NVFP4 recipe → verifies task-level accuracy deltas (not just WikiText perplexity) → emits fused chip routines.

## 3. Two-Week Prototype

Run automated outlier profiling + outlier-smoothing rounding/AWQ/SVDQuant recipe selection on 3 open models (LLM, VLM, Diffusion) targeting INT4/FP4, measuring both chip routine decode tok/s and task-eval retention against manual baselines.

## 4. Falsification Threshold

Kill if automated recipe search fails to beat default AWQ/FP8 on either task-accuracy retention (>=2% gain) or latency (>=15% speedup) within a 30-minute calibration budget.
