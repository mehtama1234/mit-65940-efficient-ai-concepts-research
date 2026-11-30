# Lecture 06: Quantization (Part II): Granularity, PTQ, QAT & Mixed Precision

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`linear-quantization-granularity-qat`](../why-ladder/linear-quantization-granularity-qat.md)
- **Official Video:** https://www.youtube.com/watch?v=lPKZZyQxQXY
- **Pinned Slide Text:** `raw-material/slides/text/lec-06.txt` (80 slides, SHA-256 `f12a86891a407431…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Quantized convolution, Post-Training Quantization (PTQ), per-tensor/channel/group granularity, dynamic-range calibration (Min-Max, KL/entropy, MSE), Quantization-Aware Training (QAT & STE), Binary/Ternary (BNN/TTQ), and HAQ mixed precision.

## Inspected Slide Milestones

- Quantization
- K-Means-based Weight Quantization
- Linear Quantized Convolution Layer
- Symmetric Linear Quantization on Weights
- VS-Quant: Per-vector Scaled Quantization
- Dynamic Range for Quantization
- Quantization-Aware Training
- Binary/Ternary Quantization
- Binarization
- Accuracy Degradation of Binarization
- Mixed-Precision Quantization
- Solution: Design Automation

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
