# Slicing Early Images Into Spatial Patches Fits High-Resolution Vision Inside 256 KB Microcontroller Memory

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `boundary_constraint`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does a vision model whose stored weights fit comfortably inside a microcontroller's 1 MB permanent storage still crash on startup with an out-of-memory error?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-07.txt` (75 slides) — SHA-256 `b8298723ad49c04d…`
- `raw-material/slides/text/lec-08.txt` (108 slides) — SHA-256 `e55c56572dad54e1…`
- `raw-material/slides/text/lec-09.txt` (84 slides) — SHA-256 `0d3e731c48702e05…`
- `raw-material/slides/text/lec-10.txt` (93 slides) — SHA-256 `22e6fef5d4945868…`
- `analysis/why-ladder/once-for-all-supernet-decoupled-nas.json` — SHA-256 `064cd4e1b68cdbf4…`
- `analysis/why-ladder/edge-hardware-co-design-naas.json` — SHA-256 `0d6d7fd2b23863e1…`
- `analysis/why-ladder/knowledge-student copying-capacity-transfer.json` — SHA-256 `26452224fcd5d565…`
- `analysis/why-ladder/mcunet-fast on-chip scratchpad-peak-activation-budgeting.json` — SHA-256 `81f1a2dac23065fa…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 7, 8, 9, and 10 (and Lab 3 on architecture search).

- **Lecture 7 (`raw-material/slides/text/lec-07.txt`):** Reviews depthwise and group convolutions and inverted bottlenecks, then formalizes architecture search spaces and search methods.
- **Lecture 8 (`raw-material/slides/text/lec-08.txt`):** Introduces weight-sharing supernets, Once-for-All (OFA) progressive shrinking decoupling training from per-device search, and joint model-accelerator co-search (NAAS).
- **Lecture 9 (`raw-material/slides/text/lec-09.txt`):** Covers teacher-to-student training (soft teacher scores and feature matching, self-transfer) and NetAug capacity augmentation for tiny models.
- **Lecture 10 (`raw-material/slides/text/lec-10.txt`):** Addresses microcontrollers (~256 KB working fast on-chip scratchpad, ~1 MB permanent Flash) via MCUNet system-algorithm co-design, two-stage memory-aware TinyNAS, and MCUNetV2 patch-based inference.

## First-Principles Causal Chain

1. On microcontrollers without external main memory, fixed on-chip working memory (fast on-chip scratchpad) sets a hard feasibility wall: early high-resolution layers generate live intermediate feature maps that overflow working memory even when static weights fit in permanent Flash.
2. Training a separate network from scratch for every hardware target multiplies compute cost linearly with device count.
3. Coupling Once-for-All weight-sharing supernets, teacher-to-student score transfer and NetAug, TinyNAS memory-aware search spaces, and MCUNetV2 spatial patch slicing fits high-resolution vision inside 256 KB working memory without retraining per device.

## Evidence Boundaries

Lectures 7–10 establish OFA, NAAS, teacher-to-student transfer, NetAug, TinyNAS, and MCUNetV2. Peak working-memory reduction via `4×4` patch slicing (`12.25×` drop from `1,568.0 KB` to `128.0 KB`) and supernet amortization (`16.67×` across 20 devices) are verified in `labs/lab04_hardware_aware_nas_and_tinyml_sram.py`.

## Mathematical Derivations & Hardware Equations

1. **Once-for-All (OFA) Cost Amortization (Lecture 8):**
   - Independent hardware-aware architecture search for `N` devices costs `O(N * C_search)`.
   - OFA trains one weight-sharing supernet via **Progressive Shrinking** (elastic filter size `{7,5,3}` → depth `{4,3,2}` → width `{6,4,3}`) at cost `~1.2 * C_train`, then extracts each device's optimal subnetwork via an accuracy predictor and latency lookup table (`16.67×` training savings across `N = 20` devices).
2. **MCUNet Peak Working-Memory Wall & Patch-Based Execution (Lecture 10):**
   - Standard layer-by-layer execution requires `Peak_SRAM = max_l (Size(in_l) + Size(out_l))`.
   - Early MobileNetV2 inverted bottleneck (`112×112×32 → 112×112×96` 8-bit): `401 KB + 1204 KB = 1,605 KB` — over `6×` larger than a 256 KB working-memory chip even when weights fit in 1 MB Flash.
   - **MCUNetV2 Patch-Based Execution:** Splits the first `k` high-resolution stages into `P × P` spatial tiles (`P = 4`), executing all `k` stages per tile before merging at lower resolution: peak working memory drops from `1,568.0 KB → 128.0 KB` (`12.25×` reduction), with receptive-field redistribution minimizing border recomputation.
