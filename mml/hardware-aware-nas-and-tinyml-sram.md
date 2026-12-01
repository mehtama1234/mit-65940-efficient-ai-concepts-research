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
