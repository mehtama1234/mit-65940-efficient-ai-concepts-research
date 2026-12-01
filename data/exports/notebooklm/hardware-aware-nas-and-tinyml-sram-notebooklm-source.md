# mit-65940-efficient-ai-concepts-research — Why does a tiny model that fits in storage still crash a microcontroller, and how do you design one family for every chip?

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
## Mathematical Derivations & Hardware Equations
1. **Once-for-All (OFA) Cost Amortization (Lec 8):**
   - Independent hardware-aware NAS for `N` devices costs `O(N * C_search)`.
   - OFA trains one weight-sharing supernet via **Progressive Shrinking** (elastic kernel `{7,5,3}` → depth `{4,3,2}` → width `{6,4,3}`) at cost `~1.2 * C_train`, then extracts each device's optimal subnet via an accuracy predictor + latency lookup table in `O(1)` GPU-minutes.
2. **MCUNet Peak Activation SRAM Wall & Patch-Based Inference (Lec 10):**
   - Standard layer-by-layer execution requires `Peak_SRAM = max_l (Size(in_l) + Size(out_l))`.
   - Early MobileNetV2 inverted bottleneck (`112×112×32 → 112×112×96` INT8): `401 KB + 1204 KB = 1,605 KB` — **6.2× over a 256 KB SRAM MCU** even when weights fit in 1 MB Flash!
   - **MCUNetV2 Patch-Based Execution:** Splits the first `k` high-resolution stages into `P × P` spatial tiles (`P = 4`), executing all `k` stages per tile before merging at lower resolution: peak SRAM drops from `1,568 KB → 128 KB` (`12.2×` reduction), with receptive-field redistribution minimizing border recomputation.

---

# Why does a tiny model that fits in storage still crash a microcontroller, and how do you design one family for every chip?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** shelf, desk, peak, patch, share, fit

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why can a model that fits easily on a microcontroller's storage shelf still crash on layer 2, and how does one shared supernet serve dozens of chips?

A microcontroller has a roomy storage shelf for weights but a tiny working desk for live sketches. Early image layers draw huge temporary sketches that overflow the peak desk limit and crash. Working one small patch at a time and slicing devices from one shared parent network lets models fit every chip, unless the device already has megabytes of spare memory.

## 5-Rung Why-Ladder (Fundamental Limit: `boundary_constraint`)
1. **What changed:** Combining Once-for-All (OFA) weight-sharing supernets, soft-target Knowledge Distillation/NetAug, two-stage SRAM-aware TinyNAS, NAAS accelerator co-search, and MCUNetV2 patch-based early-layer inference.
2. **Why it helps:** Slicing early high-resolution feature maps into spatial patches cuts peak live SRAM by 4x to 8x, while training one shared OFA supernet amortizes search across many chips without retraining from scratch.
3. **Why that matters:** Microcontrollers have hard ~256 KB SRAM ceilings with no external DRAM to spill into; exceeding the ceiling on even one layer crashes execution completely.
4. **Simple picture:** Picture painting a huge mural on a tiny workbench by unrolling one small square patch at a time, using one adjustable stencil kit tailored once for every room size.
5. **What would disprove it:** If a standard layer-by-layer network runs high-resolution vision inside 256 KB SRAM without patch slicing or shrinking input size, then peak activation SRAM is not the binding boundary.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Editing a giant panoramic photo on an old phone with almost no RAM by cropping and filtering one strip at a time instead of loading the entire uncompressed canvas.
- **Where the analogy breaks:** Convolutional receptive fields overlap across patch borders, so MCUNetV2 must redistribute receptive fields or recompute thin border overlaps rather than treating strips as independent.
- **Boundary / counterexample:** If the target chip has abundant DRAM/SRAM or processes tiny low-resolution inputs, full-frame layer-by-layer execution fits without patch slicing or supernet search.
- **Transfer puzzle:** An IoT sensor chip has 1 MB Flash and 256 KB SRAM. A quantized vision model takes only 300 KB of weights yet crashes out of memory on layer 2. *Predict why pruning weights to 150 KB will not fix the crash, and name the execution change that makes it run at full resolution.*
  - *Strong answer:* Distinguishes Flash (weights) from SRAM (peak live activations), diagnoses early-layer activation overflow, and proposes MCUNetV2 patch-based inference plus TinyNAS SRAM budgeting.
  - *Common misconception:* Tries to prune or quantize weights further assuming smaller Flash size fixes the layer-2 SRAM crash.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **MCUNetV2 Patch-Based Inference** (Running early layers one small spatial patch at a time to shrink peak desk memory), **Once-for-All (OFA) Supernet & TinyNAS** (Training one shared parent network once and slicing custom subnetworks for each chip's exact limits), **Knowledge Distillation & NetAug** (Transferring soft teacher hints and temporary training width to boost tiny model accuracy)
- **Source:** `research/deep-surveys/hardware-aware-nas-and-tinyml-sram.md` (SHA-256: `cb75573b02a2c96c…`)
- **What proof does not establish:** Lectures 7-10 establish OFA, NAAS, KD/NetAug, TinyNAS, and MCUNetV2; exact MCU latency still depends on compiler codegen and border-recomputation trade-offs.
