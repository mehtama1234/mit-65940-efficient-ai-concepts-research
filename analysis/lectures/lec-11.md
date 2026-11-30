# Lecture 11: TinyEngine & Parallel Processing

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_roofline_and_io_aware_execution`
- **Linked Why-Ladder Packets:** [`compiler-codegen-tinyengine-parallelism`](../why-ladder/compiler-codegen-tinyengine-parallelism.md)
- **Official Video:** https://www.youtube.com/watch?v=EHsWS2OYk0g
- **Pinned Slide Text:** `raw-material/slides/text/lec-11.txt` (79 slides, SHA-256 `8a58d3a044187dc1…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Ahead-of-time model-specific code generation (TinyEngine), memory-aware scheduling, in-place depthwise convolution, loop tiling, loop unrolling, SIMD, multithreading, CUDA/Tensor Cores, im2col, and Winograd convolution.

## Inspected Slide Milestones

- TinyEngine and Parallel Processing
- Introduction to Edge AI
- Challenge: Limited Resource on Edge Devices
- Memory Hierarchy
- Parallel Computing Techniques
- Loop Tiling
- Introduction to Instruction Set
- SIMD Programming
- CUDA Programming
- Matrix multiplication intrinsics (MMA)
- Inference Optimizations
- Depthwise Conv2d, 3x3

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
