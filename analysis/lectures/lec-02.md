# Lecture 02: Basics of Neural Networks & Efficiency Metrics

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_roofline_and_io_aware_execution`
- **Linked Why-Ladder Packets:** [`roofline-arithmetic-intensity-wall`](../why-ladder/roofline-arithmetic-intensity-wall.md), [`gpu-profiling-cuda-graphs-flashattention`](../why-ladder/gpu-profiling-cuda-graphs-flashattention.md)
- **Official Video:** https://www.youtube.com/watch?v=CzGTQseaM38
- **Pinned Slide Text:** `raw-material/slides/text/lec-02.txt` (86 slides, SHA-256 `d29a07d9ecf7f781…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Core layer primitives (convolution, pooling, ResNet-50) and why #Parameters and MACs alone fail to predict wall-clock latency: latency vs. throughput, arithmetic intensity, memory-bandwidth walls, and Lab 0/1 foundations.

## Inspected Slide Milestones

- Basics of Neural Networks
- Efficient Deep Learning Techniques are Essential
- Deep Neural Network
- Convolution Layer
- Strided Convolution Layer
- Pooling Layer
- Transformer
- VGG-16
- Efficiency Metrics
- Throughput
- Number of Parameters (#Parameters)
- Number of Activations (#Activations)

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
