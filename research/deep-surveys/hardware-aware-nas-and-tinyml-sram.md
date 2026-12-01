# Wave 1 · Pillar 4: Hardware-Aware NAS (OFA/NAAS), Knowledge Distillation & MCUNet TinyML

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `boundary_constraint`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-07.txt` (75 slides) — SHA-256 `b8298723ad49c04d…`
- `raw-material/slides/text/lec-08.txt` (108 slides) — SHA-256 `e55c56572dad54e1…`
- `raw-material/slides/text/lec-09.txt` (84 slides) — SHA-256 `0d3e731c48702e05…`
- `raw-material/slides/text/lec-10.txt` (93 slides) — SHA-256 `22e6fef5d4945868…`
- `analysis/why-ladder/once-for-all-supernet-decoupled-nas.json` — SHA-256 `064cd4e1b68cdbf4…`
- `analysis/why-ladder/edge-hardware-co-design-naas.json` — SHA-256 `0d6d7fd2b23863e1…`
- `analysis/why-ladder/knowledge-distillation-capacity-transfer.json` — SHA-256 `26452224fcd5d565…`
- `analysis/why-ladder/mcunet-sram-peak-activation-budgeting.json` — SHA-256 `81f1a2dac23065fa…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 7, 8, 9, and 10 (and Lab 3: Neural Architecture Search).
- **Lecture 7 (`lec-07.txt`):** Reviews depthwise/group convolutions and inverted bottlenecks, then formalizes NAS search spaces and search strategies.
- **Lecture 8 (`lec-08.txt`):** Introduces weight-sharing supernets, Once-for-All (OFA) progressive shrinking decoupling training from per-device search, and joint model-accelerator co-search (NAAS).
- **Lecture 9 (`lec-09.txt`):** Covers Knowledge Distillation (soft teacher logits/features, self-distillation) and NetAug capacity augmentation for tiny models.
- **Lecture 10 (`lec-10.txt`):** Addresses microcontrollers (~256 KB SRAM, ~1 MB Flash) via MCUNet system-algorithm co-design, two-stage memory-aware TinyNAS, and MCUNetV2 patch-based inference.

## First-Principles Causal Chain
1. On microcontrollers without external DRAM, fixed on-chip SRAM imposes a hard feasibility wall: early high-resolution layers generate peak live activations that crash execution even when static weights fit in Flash.
2. Training a separate network from scratch for every hardware target explodes compute linearly with device count.
3. Coupling OFA weight-sharing supernets, soft-target distillation/NetAug, TinyNAS SRAM-aware spaces, and MCUNetV2 patch-based spatial slicing fits high-resolution vision inside 256 KB SRAM without retraining per device.

## Evidence Boundaries
Lectures 7-10 establish OFA, NAAS, KD/NetAug, TinyNAS, and MCUNetV2; peak activation SRAM reduction via patch slicing and supernet amortization are verified in `labs/lab04_hardware_aware_nas_and_tinyml_sram.py`.
