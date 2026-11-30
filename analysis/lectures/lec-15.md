# Lecture 15: Long-Context LLMs & Unified Serving

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`long-context-sparse-attention-lserve`](../why-ladder/long-context-sparse-attention-lserve.md)
- **Official Video:** https://www.youtube.com/watch?v=_sHTMuOQY5A
- **Pinned Slide Text:** `raw-material/slides/text/lec-15.txt` (88 slides, SHA-256 `df710c2fff02b3f3…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

LongLoRA context extension, Needle-in-a-Haystack evaluation, StreamingLLM attention sinks for infinite streaming, DuoAttention (retrieval vs. streaming heads), and LServe hierarchical paging for unified long-context serving.

## Inspected Slide Milestones

- Long-Context LLM
- LongLoRA: Efficient Fine-Tuning of Long-Context LLMs
- KV Cache Optimizations
- The “Attention Sink” Phenomenon
- Streaming Performance
- Attention Sinks in Other Transformers
- DuoAttention: Fit 3.3 Million Tokens in a Single GPU
- Optimization-Based Identification of Retrieval Heads
- Decoding Memory and Latency Improvements
- The Limits of Previous Methods
- LServe: Unified Sparse Attention for Long-Context LLMs
- Reusable Page Selector

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
