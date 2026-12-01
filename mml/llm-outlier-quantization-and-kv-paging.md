# Why do language models break under plain 4-bit rounding and run out of memory long before math cores fill up?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** spike, shift, block, empty, share, fit

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do shifting outlier spikes onto weights and breaking stored chat notes into small blocks enable fast multi-user LLM serving?

Large language models carry a few huge input spikes that ruin plain 4-bit rounding, while reserving giant empty memory strips per chat wastes over half of GPU memory. Shifting part of each spike onto matching weights keeps math exact, and splitting stored notes into small blocks lets you fill empty gaps and share common starts. Together they fit far more users, unless every chat has a fixed tiny length and flat inputs.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Migrating activation spike scale onto weights (SmoothQuant), scaling activation-salient weight channels (AWQ/QServe), and managing KV caches in non-contiguous blocks with copy-on-write prefix sharing (PagedAttention).
2. **Why it helps:** Per-channel scale migration preserves exact dot products while shrinking activation dynamic range for 4-bit/8-bit buckets, and block-level KV paging eliminates >60% contiguous max-length fragmentation.
3. **Why that matters:** Autoregressive LLM decoding is capped by HBM capacity and bandwidth—every wasted empty KV slot or extra byte per weight directly throttles concurrent users and tokens per second.
4. **Simple picture:** Picture two hikers balancing a heavy trunk across a narrow bridge while a hotel stops blocking whole 30-day wings per guest and assigns single open rooms from a shared ledger.
5. **What would disprove it:** If uniform per-tensor INT4 matches SmoothQuant/AWQ on outlier-heavy LLMs or contiguous max-length buffers fit as many variable-length requests as PagedAttention, then outlier range distortion and KV fragmentation are not limiting serving.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Rewriting 100 times 0.02 as 10 times 0.20 to fit a small calculator, while storing files on disk in scattered 4 KB pages instead of forcing every file to claim a continuous 100 MB strip.
- **Where the analogy breaks:** Disk pages are read sequentially by an OS, whereas PagedAttention gathers scattered KV blocks in parallel inside fused CUDA kernels and SmoothQuant/AWQ fix calibration scales offline.
- **Boundary / counterexample:** If workloads have uniform short fixed lengths with zero shared prompts and no activation outliers, static buffers and uniform quantization leave little extra room to gain.
- **Transfer puzzle:** A coding assistant serves 500 developers sharing an 8,000-token repo header with replies from 20 to 1,500 tokens; GPU memory hits 95% at batch 12 and naive 4-bit weights break chat quality. *Predict why faster math cores alone will not raise concurrency, and name the two memory-and-quantization fixes that multiply capacity.*
  - *Strong answer:* Explains serving is HBM-capacity and outlier-quantization bound; recommends PagedAttention with prefix block sharing for the 8k header plus AWQ/SmoothQuant outlier-aware 4-bit quantization.
  - *Common misconception:* Assumes buying faster compute cores (same HBM) or clipping outlier channels fixes both capacity and quality.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **SmoothQuant & AWQ (Activation-Aware Weight Quantization)** (Shifting input spike scale onto weights or protecting the 1% salient weight channels before rounding), **PagedAttention & Prefix Sharing** (Splitting growing KV notes into scattered small blocks and sharing identical starts), **Continuous (Iteration-Level) Batching** (Swapping finished chats out and new ones in at every single token step)
- **Source:** `research/deep-surveys/llm-outlier-quantization-and-kv-paging.md` (SHA-256: `885b0c0c40c7e9f3…`)
- **What proof does not establish:** Lectures 12-13 cover SmoothQuant, AWQ, QServe, and PagedAttention; exact serving throughput also depends on prefill/decode mix and interconnect speed.
