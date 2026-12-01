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
