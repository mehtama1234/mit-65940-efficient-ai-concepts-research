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
