# Lecture 13: LLM Quantization and Deployment Techniques

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`llm-outlier-quantization-awq-smoothquant`](../why-ladder/llm-outlier-quantization-awq-smoothquant.md), [`paged-kv-cache-and-serving-memory`](../why-ladder/paged-kv-cache-and-serving-memory.md)
- **Official Video:** https://www.youtube.com/watch?v=8TbTEyeQd8I
- **Pinned Slide Text:** `raw-material/slides/text/lec-13.txt` (83 slides, SHA-256 `0b624a981a9bcd01…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Systematic LLM activation outliers, SmoothQuant per-channel migration, Activation-Aware Weight Quantization (AWQ), QServe (W4A8KV4), PagedAttention KV-cache block mapping, prefix sharing, and continuous batching.

## Inspected Slide Milestones

- LLM Deployment Techniques
- Quantization
- Understanding the Quantization Difficulty of LLMs
- Ablation Study on the Migration Strength α
- SmoothQuant is Accurate and Efficient
- W4A16 for Single-batch serving
- AWQ: Activation-aware Weight Quantization MIT HAN Lab33
- AWQ: Activation-aware Weight Quantization MIT HAN Lab40
- QServe: W4A8KV4 Quantization and System Co-design for Eﬃcient LLM Serving
- Contextual Sparsity
- •Diﬀerent routing mechnisms
- •Time To First Token (TTFT): Measures how quickly users begin to see model output after

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
