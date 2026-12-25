# Pinning Opening Sink Words and Separating Retrieval Heads Shrinks Long-Context Memory Nearly Fourfold

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does evicting the very first four words of a chat break a sliding-window language model, and why do only a quarter of attention heads actually need the full 128k history?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-15.txt` (88 slides) — SHA-256 `df710c2fff02b3f3…`
- `analysis/lectures/lec-15.md` — SHA-256 `5db3aac3f61269b4…`
- `analysis/why-ladder/long-context-sparse-attention-lserve.json` — SHA-256 `c05ddee7d5215fc0…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lecture 15 (`raw-material/slides/text/lec-15.txt` and `analysis/lectures/lec-15.md`).

- **Lecture 15 (`raw-material/slides/text/lec-15.txt`):** Covers LongLoRA long-context adaptation, Needle-in-a-Haystack recall tests, StreamingLLM for infinite streaming chats, DuoAttention separating full-history retrieval heads from local streaming heads (with chunked prompt reading), and LServe hierarchical paging for unified long-context serving.

## First-Principles Causal Chain

1. Dense attention over 128k+ words forces every attention head to store and haul gigabytes of saved key-value notes for every generated word.
2. Naive sliding windows that drop the opening words fail abruptly because softmax normalization must sum to one and dumps unneeded probability mass onto those opening sink words.
3. Keeping the opening sink words plus a local sliding window for streaming heads (StreamingLLM and DuoAttention), while keeping full hierarchically paged history blocks only for retrieval heads (LServe), slashes saved-note memory and wire traffic while keeping long-range recall intact.

## Evidence Boundaries

Lecture 15 establishes LongLoRA, StreamingLLM, DuoAttention, and LServe. Saved-note memory and bandwidth savings across retrieval-head ratios (`16.0 GB` down to `4.09 GB`, `3.91×` reduction at `25%` retrieval heads) are simulated deterministically in `labs/lab07_long_context_attention_sinks_and_lserve.py`.

## Mathematical Derivations & Hardware Equations

1. **Saved-Note Scaling & Softmax Sinks (Lecture 15):**
   - Dense key-value footprint: `Bytes_KV = 2 * L_layers * H_kv * d_head * S_ctx * bpe`. For 32 layers, 8 grouped-query heads, `d = 128`, 16-bit floats at `S_ctx = 128k` (`131,072` words): **`16.0 GB` per single conversation**.
   - Softmax requires `Σ_j softmax(q_i · k_j / √d) = 1`. Even when a head needs no distant match from history, it must place probability mass somewhere—dumping it onto the first few visible words (**attention sinks**). Evicting those opening words redistributes huge scores across remaining keys and ruins output quality.
2. **DuoAttention & LServe Memory/Bandwidth Formula:**
   - Let `ρ` be the fraction of retrieval heads (keeping full `S_ctx`) and `1 - ρ` be streaming heads (keeping `S_sink + S_win`, e.g., `4 + 1020 = 1024`).
   - Effective saved-note length: `S_eff = ρ S_ctx + (1 - ρ)(S_sink + S_win)`.
   - At `ρ = 0.25, S_ctx = 131,072`: `S_eff = 33,536` → **`3.91×` saved-note memory and decode wire-traffic reduction** (`16.0 GB → 4.09 GB`) with intact needle-in-a-haystack recall.
