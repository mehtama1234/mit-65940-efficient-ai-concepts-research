# Lecture 10: MCUNet: TinyML on Microcontrollers

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml`
- **Linked Why-Ladder Packets:** [`mcunet-sram-peak-activation-budgeting`](../why-ladder/mcunet-sram-peak-activation-budgeting.md), [`edge-hardware-co-design-naas`](../why-ladder/edge-hardware-co-design-naas.md)
- **Official Video:** https://www.youtube.com/watch?v=vyd1bFxPjL8
- **Pinned Slide Text:** `raw-material/slides/text/lec-10.txt` (93 slides, SHA-256 `22e6fef5d4945868…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Running CNNs under 256 KB SRAM and 1 MB Flash limits: system-algorithm co-design (MCUNet), two-stage memory-aware TinyNAS, and MCUNetV2 patch-based inference to break the early-layer peak-activation SRAM wall.

## Inspected Slide Milestones

- MCUNet and TinyML
- What is TinyML?
- Deep Learning Going “Tiny”
- Running CNNs on Microcontrollers
- DRAM/Flash
- MCUNet: System-Algorithm Co-design
- Problem: what is the right search space?
- Outperforming Manual & NAS Models
- In memory
- Tiny Object Detection
- Audio Deep Learning Applications on Tiny Devices
- CNN for Small-footprint Keyword Spotting

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
