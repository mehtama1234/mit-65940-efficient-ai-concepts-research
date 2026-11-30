# Lecture 07: Neural Architecture Search (Part I): Primitives & Search Spaces

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml`
- **Linked Why-Ladder Packets:** [`once-for-all-supernet-decoupled-nas`](../why-ladder/once-for-all-supernet-decoupled-nas.md), [`edge-hardware-co-design-naas`](../why-ladder/edge-hardware-co-design-naas.md)
- **Official Video:** https://www.youtube.com/watch?v=47nNIPj3B98
- **Pinned Slide Text:** `raw-material/slides/text/lec-07.txt` (75 slides, SHA-256 `b8298723ad49c04d…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Efficiency-accuracy frontiers, primitive ops (group conv, depthwise separable conv, inverted bottleneck), classic mobile blocks, and transitioning from manual design to automated NAS search spaces and search strategies.

## Inspected Slide Milestones

- Neural Architecture Search
- Trade-off Between Efficiency and Accuracy
- Recap: Primitive Operations
- Classic Building Blocks
- •Depthwise convolution is an extreme case of group convolution where the group number equals
- •Depthwise convolution has a much lower capacity compared to normal convolution.
- From Manual Design to Automatic Design
- Manually-Designed Neural Networks
- Illustration of NAS
- •Search space is a set of candidate neural network architectures.
- Search Space
- Input

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
