# mit-65940-efficient-ai-concepts-research — Why do language models break under plain 4-bit rounding and run out of memory long before math cores fill up?

# Wave 2 · Pillar 5: LLM Activation Outliers (SmoothQuant/AWQ) & Paged KV-Cache Serving

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-12.txt` (87 slides) — SHA-256 `fc4b4b9c19d518e4…`
- `raw-material/slides/text/lec-13.txt` (83 slides) — SHA-256 `0b624a981a9bcd01…`
- `analysis/lectures/lec-12.md` — SHA-256 `257554e2b70082a7…`
- `analysis/lectures/lec-13.md` — SHA-256 `8138a041f43dfd8b…`
- `analysis/why-ladder/llm-outlier-quantization-awq-smoothquant.json` — SHA-256 `54ab899867daa467…`
- `analysis/why-ladder/paged-kv-cache-and-serving-memory.json` — SHA-256 `ef9bf9292b18dfca…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 12 and 13 (and Labs 4-5: Quantization & Laptop LLM Deployment).
- **Lecture 12 (`lec-12.txt`):** Covers Transformer tokenization, causal masking, decoder-only prefill vs. decode regimes, KV-cache growth, Multi-Query Attention (MQA), and multimodal LLMs.
- **Lecture 13 (`lec-13.txt`):** Diagnoses systematic LLM activation outliers, derives SmoothQuant per-channel migration, Activation-Aware Weight Quantization (AWQ), QServe (W4A8KV4), PagedAttention block tables, parallel-sampling prefix sharing, and continuous batching.

## First-Principles Causal Chain
1. Autoregressive LLM decoding is strictly memory-bandwidth and HBM-capacity bound because every new token reads all weights plus the growing KV cache.
2. Naive 4-bit/8-bit quantization fails on LLMs because ~1% of activation channels carry 50x-100x spikes; SmoothQuant migrates scale onto matching weights while AWQ scales up activation-salient weight channels before rounding.
3. Contiguous max-length KV reservations waste >60% of HBM on unused future slots; PagedAttention splits KV history into small non-contiguous blocks with copy-on-write prefix sharing to multiply concurrent serving capacity.

## Evidence Boundaries
Lectures 12-13 establish SmoothQuant, AWQ, QServe, and PagedAttention; both SmoothQuant outlier MSE reduction and PagedAttention fragmentation collapse are verified in `labs/lab05_llm_outlier_quantization_and_kv_paging.py`.
## Mathematical Derivations & Hardware Equations
1. **SmoothQuant Equivalent Scale Migration (Lec 13):**
   - For `Y = X W`, apply diagonal per-channel migration `s ∈ R^{C_in}`:
     `Y = (X diag(s)^(-1)) (diag(s) W) = X_hat W_hat`.
   - Optimal channel scale: `s_j = max(|X_j|)^α / max(|W_j|)^(1 - α)` (typically `α = 0.5`), folding `diag(s)^(-1)` into the preceding LayerNorm/RMSNorm for zero runtime overhead.
2. **AWQ Salient Weight Protection:**
   - Quantizing weight `w` scaled by `s > 1` gives `Q(w s) / s * x`: rounding error shrinks by `1 / s` whenever `s > 1` does not overflow the group's max.
   - AWQ searches `s = s_X^α` (`α ∈ [0, 1]`) guided strictly by input activation magnitude `s_X = mean(|X|, dim=token)`, protecting the `~1%` salient channels without mixed-precision hardware stalls.
3. **PagedAttention Block Table & Fragmentation Math:**
   - Contiguous reservation wastes `W_contig = 1 - mean(L_i) / L_max` (for `L_i ~ U[64, 1400], L_max = 2048`: `~64.6%` wasted!).
   - PagedAttention with block size `B = 16` wastes at most `(B - 1) / 2 ≈ 7.5` tokens per sequence (`~1.1%` waste), yielding `~2.8×` higher concurrent batch capacity plus copy-on-write prefix sharing across parallel samples.

---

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
- **Source:** `research/deep-surveys/llm-outlier-quantization-and-kv-paging.md` (SHA-256: `5c35d16569480a53…`)
- **What proof does not establish:** Lectures 12-13 cover SmoothQuant, AWQ, QServe, and PagedAttention; exact serving throughput also depends on prefill/decode mix and interconnect speed.
