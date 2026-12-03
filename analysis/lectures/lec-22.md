# Lecture 22: Distributed Training (Part II): Hybrid Parallelism, Gradient Compression & Delayed Updates

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026, Dec 1, 2026)
- **Theme:** `distributed_training_and_production_serving`
- **Linked MML Packet:** [`production-serving-and-distributed-training-ii`](../../mml/production-serving-and-distributed-training-ii.md)
- **Official Video:** https://www.youtube.com/watch?v=W0acduQHHjY
- **Pinned Slide PDF:** `raw-material/slides/pdfs/Lec20-Distributed-Training-II.pdf` (SHA-256 `f1abfc17cf00a63b…`, filename as published on MIT Han Lab Dropbox)
- **Pinned Slide Text:** `raw-material/slides/text/lec-22.txt` (76 slides, SHA-256 `554169bc2e1927d5…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Hybrid 2D/3D/2D-Sequence parallelism and automatic parallelization (Alpa inter-op DP + intra-op ILP); bandwidth vs. speed-of-light latency bottlenecks in distributed training; gradient pruning (Sparse Communication, Deep Gradient Compression with momentum correction and warm-up, PowerSGD low-rank factorization); gradient quantization (1-Bit SGD, Threshold Quantization, TernGrad); and Delayed Gradient Averaging (DGA) with staleness correction.

## Inspected Slide Milestones

- Slides 4–8: 2D (DP+PP, PP+TP, LongVILA 2D Sequence Parallelism) and 3D Parallelism (Megatron-LM / DeepSpeed)
- Slides 9–14: Alpa unified compiler — hierarchical inter-op (dynamic programming) and intra-op (0-1 ILP) search
- Slides 16–22: Communication bandwidth bottleneck (20 Gbps Ethernet) and network latency scaling (1us rack to 1s WAN: 1.4x wireless, 3.5x–5.8x cross-world slowdown)
- Slides 26–51: Sparse Communication & Deep Gradient Compression (DGC) — residual error feedback, momentum correction (accumulating velocity instead of raw gradients), warm-up sparsity, achieving 277x–608x compression across ResNet-110, AlexNet/VGG ImageNet, LM, and speech
- Slides 52–55: Sparse gradient densification during All-Reduce and PowerSGD low-rank matrix factorization (constant-cost All-Reduce)
- Slides 57–60: Gradient quantization — 1-Bit SGD with error accumulation, Threshold Quantization, and unbiased stochastic TernGrad
- Slides 62–74: Bandwidth vs. speed-of-light latency (162ms Shanghai–Boston), Delayed Gradient Averaging (DGA) overlapping D-step delayed communication with local compute via staleness correction `w = w - lr * (g - G[t-D] + avg_g)`

## Next Step

Read [`research/deep-surveys/production-serving-and-distributed-training-ii.md`](../../research/deep-surveys/production-serving-and-distributed-training-ii.md) and [`mml/production-serving-and-distributed-training-ii.md`](../../mml/production-serving-and-distributed-training-ii.md) for full derivations, plain-language mental models, and the Wave 4 Zero-GPU verification lab (`labs/lab12_production_serving_and_distributed_training_ii.py`).
