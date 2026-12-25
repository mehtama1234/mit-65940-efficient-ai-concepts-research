# Migrating Activation Spikes Onto Weights and Paging Saved Notes Multiplies Language Model Serving Capacity

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why do 1% of internal signal channels break 4-bit language model compression, and why do contiguous chat-history reservations waste nearly two-thirds of fast GPU memory?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-12.txt` (87 slides) — SHA-256 `fc4b4b9c19d518e4…`
- `raw-material/slides/text/lec-13.txt` (83 slides) — SHA-256 `0b624a981a9bcd01…`
- `analysis/lectures/lec-12.md` — SHA-256 `257554e2b70082a7…`
- `analysis/lectures/lec-13.md` — SHA-256 `8138a041f43dfd8b…`
- `analysis/why-ladder/llm-outlier-number-rounding-awq-outlier-smoothing rounding.json` — SHA-256 `54ab899867daa467…`
- `analysis/why-ladder/paged-past-word note cache-and-serving-memory.json` — SHA-256 `ef9bf9292b18dfca…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 12 and 13 (and Labs 4–5 on low-bit packing and laptop language model deployment).

- **Lecture 12 (`raw-material/slides/text/lec-12.txt`):** Covers word splitting, causal masking, prompt-reading versus step-by-step reply generation, saved key-value note growth, Multi-Query Attention (MQA), and multimodal language models.
- **Lecture 13 (`raw-material/slides/text/lec-13.txt`):** Diagnoses systematic activation spikes in large language models, derives outlier-smoothing rounding per-channel scale migration, Activation-Aware Weight Protection (AWQ), QServe (4-bit weights, 8-bit activations, 4-bit saved notes), PagedAttention block tables, parallel-sampling prefix sharing, and continuous batching.

## First-Principles Causal Chain

1. Step-by-step language model decoding is strictly limited by memory wire bandwidth and high-bandwidth memory capacity because every new word reads all stored weights plus the growing saved key-value history.
2. Naive 4-bit or 8-bit rounding fails on large language models because roughly 1% of activation channels carry 50×–100× spikes; outlier-smoothing rounding shifts scale onto matching weights while AWQ scales up activation-salient weight channels before rounding.
3. Contiguous max-length key-value reservations waste over 60% of high-bandwidth memory on unused future slots; PagedAttention splits saved notes into small non-contiguous blocks with copy-on-write prefix sharing to multiply concurrent serving capacity.

## Evidence Boundaries

Lectures 12–13 establish outlier-smoothing rounding, AWQ, QServe, and PagedAttention. Both outlier-smoothing rounding outlier error reduction (`28.82×`) and PagedAttention fragmentation collapse (`64.65%` down to `1.11%` waste, `2.8×` batch capacity) are verified in `labs/lab05_llm_outlier_quantization_and_kv_paging.py`.

## Mathematical Derivations & Hardware Equations

1. **outlier-smoothing rounding Equivalent Scale Migration (Lecture 13):**
   - For `Y = X W`, apply diagonal per-channel migration `s ∈ R^{C_in}`:
     `Y = (X diag(s)^(-1)) (diag(s) W) = X_hat W_hat`.
   - Optimal channel scale: `s_j = max(|X_j|)^α / max(|W_j|)^(1 - α)` (typically `α = 0.5`), folding `diag(s)^(-1)` into the preceding normalization layer for zero runtime overhead.
2. **AWQ Salient Weight Protection:**
   - Rounding weight `w` scaled by `s > 1` gives `Q(w s) / s * x`: rounding error shrinks by `1 / s` whenever `s > 1` does not overflow the group's max.
   - AWQ searches `s = s_X^α` (`α ∈ [0, 1]`) guided strictly by input activation magnitude `s_X = mean(|X|, dim=step)`, protecting the `~1%` salient channels without mixed-precision hardware stalls (`28.82×` lower 4-bit MSE in Lab 5: `0.08704` → `0.00302`).
3. **PagedAttention Block Table & Fragmentation Math:**
   - Contiguous reservation wastes `W_contig = 1 - mean(L_i) / L_max` (for `L_i ~ U[64, 1400], L_max = 2048`: `64.65%` wasted).
   - PagedAttention with block size `B = 16` wastes at most `(B - 1) / 2 ≈ 7.5` word slots per sequence (`1.11%` waste), yielding `2.8×` higher concurrent batch capacity plus copy-on-write prefix sharing across parallel samples.
