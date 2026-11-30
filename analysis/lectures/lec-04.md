# Lecture 04: Pruning and Sparsity (Part II): Ratios & Sparse Hardware

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`structured-nm-pruning-sparse-hardware`](../why-ladder/structured-nm-pruning-sparse-hardware.md)
- **Official Video:** https://www.youtube.com/watch?v=y-WU7PVj0cg
- **Pinned Slide Text:** `raw-material/slides/text/lec-04.txt` (119 slides, SHA-256 `7c332be00382da41…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Finding per-layer pruning ratios (sensitivity analysis, AMC, NetAdapt), iterative pruning and fine-tuning, and hardware/system support for sparsity (EIE, CSC/CSR, 2:4 sparse MMA, weight-stationary dataflow, TorchSparse).

## Inspected Slide Milestones

- Pruning and Sparsity
- Selection of Neurons to Prune
- Automatic Pruning
- Finetuning Pruned Neural Networks
- System & Hardware Support for Sparsity
- Dataflow
- PE PE PE PE
- Top-5 most cited papers in 50 years of ISCA
- System Support for M:N Sparsity
- Weight-stationary computation, separate matmul for diﬀerent weights
- Computation with grouping: balancing overhead and regularity
- TorchSparse++: Overlapped memory and computation

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
