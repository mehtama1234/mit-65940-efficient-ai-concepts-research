# Lecture 05: Quantization (Part I): Number Formats & Linear Arithmetic

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`linear-quantization-granularity-qat`](../why-ladder/linear-quantization-granularity-qat.md)
- **Official Video:** https://www.youtube.com/watch?v=Qg_3N8pdK9s
- **Pinned Slide Text:** `raw-material/slides/text/lec-05.txt` (70 slides, SHA-256 `266a993a6091b8ee…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Floating-point vs. integer formats, K-Means weight quantization (Deep Compression), affine linear quantization r = S(q - Z), and integer-only quantized matrix multiplication and fully-connected layers.

## Inspected Slide Milestones

- Quantization
- Low Bit Operations are Cheaper
- Integer
- Floating-Point Number
- What is Quantization?
- Neural Network Quantization
- Before Quantization: Continuous Weight
- After Quantization: Discrete Weight after Retraining
- Huffman Coding
- Deep Compression Results
- Deep Compression on SqueezeNet
- What is Linear Quantization?

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
