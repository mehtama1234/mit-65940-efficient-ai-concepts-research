# Why do language models break under plain 4-bit rounding and run out of memory long before math cores fill up? — Clean Companion Writeup

> **Domain:** `mit-65940-efficient-ai-concepts-research` · **Fundamental Limit:** `waiting_or_movement` · **Status:** `draft_awaiting_meaning_review`

## 1. Plain-Language Takeaway
**Puzzle:** How do shifting outlier spikes onto weights and breaking stored chat notes into small blocks enable fast multi-user LLM serving?

Large language models carry a few huge input spikes that ruin plain 4-bit rounding, while reserving giant empty memory strips per chat wastes over half of GPU memory. Shifting part of each spike onto matching weights keeps math exact, and splitting stored notes into small blocks lets you fill empty gaps and share common starts. Together they fit far more users, unless every chat has a fixed tiny length and flat inputs.

## 2. 5-Rung Why-Ladder
1. **What changed:** Migrating activation spike scale onto weights (SmoothQuant), scaling activation-salient weight channels (AWQ/QServe), and managing KV caches in non-contiguous blocks with copy-on-write prefix sharing (PagedAttention).
2. **Why it helps:** Per-channel scale migration preserves exact dot products while shrinking activation dynamic range for 4-bit/8-bit buckets, and block-level KV paging eliminates >60% contiguous max-length fragmentation.
3. **Why that matters:** Autoregressive LLM decoding is capped by HBM capacity and bandwidth—every wasted empty KV slot or extra byte per weight directly throttles concurrent users and tokens per second.
4. **Simple picture:** Picture two hikers balancing a heavy trunk across a narrow bridge while a hotel stops blocking whole 30-day wings per guest and assigns single open rooms from a shared ledger.
5. **What would disprove it:** If uniform per-tensor INT4 matches SmoothQuant/AWQ on outlier-heavy LLMs or contiguous max-length buffers fit as many variable-length requests as PagedAttention, then outlier range distortion and KV fragmentation are not limiting serving.

## 3. Analogy & Where It Breaks
- **Familiar example:** Rewriting 100 times 0.02 as 10 times 0.20 to fit a small calculator, while storing files on disk in scattered 4 KB pages instead of forcing every file to claim a continuous 100 MB strip.
- **Where it breaks:** Disk pages are read sequentially by an OS, whereas PagedAttention gathers scattered KV blocks in parallel inside fused CUDA kernels and SmoothQuant/AWQ fix calibration scales offline.

## 4. Active-Recall Transfer Check
- **Scenario:** A coding assistant serves 500 developers sharing an 8,000-token repo header with replies from 20 to 1,500 tokens; GPU memory hits 95% at batch 12 and naive 4-bit weights break chat quality.
- **Question:** *Predict why faster math cores alone will not raise concurrency, and name the two memory-and-quantization fixes that multiply capacity.*
- **Strong answer:** Explains serving is HBM-capacity and outlier-quantization bound; recommends PagedAttention with prefix block sharing for the 8k header plus AWQ/SmoothQuant outlier-aware 4-bit quantization.
- **Common misconception:** Assumes buying faster compute cores (same HBM) or clipping outlier channels fixes both capacity and quality.
