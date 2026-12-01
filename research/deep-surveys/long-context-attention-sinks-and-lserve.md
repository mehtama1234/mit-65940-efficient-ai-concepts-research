# Wave 2 · Pillar 7: Long-Context Attention Sinks (StreamingLLM), DuoAttention & LServe

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-15.txt` (88 slides) — SHA-256 `df710c2fff02b3f3…`
- `analysis/lectures/lec-15.md` — SHA-256 `5db3aac3f61269b4…`
- `analysis/why-ladder/long-context-sparse-attention-lserve.json` — SHA-256 `c05ddee7d5215fc0…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lecture 15 (`lec-15.txt` and `analysis/lectures/lec-15.md`).
- **Lecture 15 (`lec-15.txt`):** Covers LongLoRA long-context fine-tuning, Needle-in-a-Haystack evaluation, StreamingLLM for infinite streaming applications, DuoAttention separating retrieval heads from streaming heads (with chunked prefilling), and LServe hierarchical paging for unified long-context serving.

## First-Principles Causal Chain
1. Dense attention over 100k+ tokens forces every attention head to store and haul gigabytes of KV cache per generated token.
2. Naive sliding windows that evict the very first tokens fail catastrophically because softmax normalization dumps excess probability mass onto opening attention-sink tokens.
3. Keeping initial sink tokens plus a local sliding window for streaming heads (StreamingLLM/DuoAttention), while preserving full hierarchically paged KV blocks only for retrieval heads (LServe), slashes KV memory and attention traffic while retaining long-range recall.

## Evidence Boundaries
Lecture 15 establishes LongLoRA, StreamingLLM, DuoAttention, and LServe; KV-cache memory and bandwidth savings across retrieval-head ratios are simulated deterministically in `labs/lab07_long_context_attention_sinks_and_lserve.py`.
## Mathematical Derivations & Hardware Equations
1. **KV-Cache Scaling & Softmax Attention Sinks (Lec 15):**
   - Dense KV footprint: `Bytes_KV = 2 * L_layers * H_kv * d_head * S_ctx * bpe`. For 32 layers, 8 GQA KV heads, `d = 128`, FP16 at `S_ctx = 128k`: **`16.0 GB` per single sequence**.
   - Softmax requires `Σ_j softmax(q_i · k_j / √d) = 1`. Even when a head needs no semantic retrieval from history, it must assign probability mass somewhere—dumping it onto the first few visible tokens (**attention sinks**). Evicting those tokens redistributes huge logits across remaining keys and collapses perplexity.
2. **DuoAttention & LServe Memory/Bandwidth Formula:**
   - Let `ρ` be the fraction of retrieval heads (keeping full `S_ctx`) and `1 - ρ` be streaming heads (keeping `S_sink + S_win`, e.g., `4 + 1020 = 1024`).
   - Effective KV length: `S_eff = ρ S_ctx + (1 - ρ)(S_sink + S_win)`.
   - At `ρ = 0.25, S_ctx = 128k`: `S_eff = 33,536` → **`3.91×` KV memory and decode bandwidth reduction** (`16.0 GB → 4.09 GB`) with intact needle-in-a-haystack recall.
