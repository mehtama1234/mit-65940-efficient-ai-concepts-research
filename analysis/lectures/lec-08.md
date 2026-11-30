# Lecture 08: Neural Architecture Search (Part II): Once-for-All & NAAS

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml`
- **Linked Why-Ladder Packets:** [`once-for-all-supernet-decoupled-nas`](../why-ladder/once-for-all-supernet-decoupled-nas.md), [`edge-hardware-co-design-naas`](../why-ladder/edge-hardware-co-design-naas.md)
- **Official Video:** https://www.youtube.com/watch?v=vQ6YFJ2FlM4
- **Pinned Slide Text:** `raw-material/slides/text/lec-08.txt` (108 slides, SHA-256 `e55c56572dad54e1…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Fast accuracy estimation via weight-sharing supernets, decoupling training from hardware search with Once-for-All (OFA) progressive shrinking across diverse devices, and joint model-accelerator search (NAAS).

## Inspected Slide Milestones

- Neural Architecture Search
- Accuracy Estimation Strategy
- ProxylessNAS: Direct Neural Architecture Search on Target Task and Hardware [Cai et al., ICLR 2019]
- Incorporate Hardware Feedback into NAS
- Latency Prediction
- Diverse Platforms and Efficiency Constraints
- Once for All Network: Train 1019 networks at the same time
- Zero-Shot NAS
- Encoding Non-numerical Parameters
- NAAS outperforms human design
- Anycost GAN
- Once-for-All for Quantum AI

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
