# MCUNet & Peak-Activation SRAM Budgeting on Microcontrollers

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:mcunet-sram-peak-activation-budgeting`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-10.txt`
- **SHA-256:** `22e6fef5d4945868ad472bafb3a878c02fe834a6a99b0b2ea6306f9a6a2937eb`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Co-designing TinyNAS (searching under hard SRAM and Flash limits) with MCUNetV2 patch-based inference that processes early high-resolution layers one small spatial tile at a time.
2. **Why it helps:** Slicing early high-resolution feature maps into small spatial patches cuts the peak live activation footprint by 4x to 8x so the layer fits inside a 256 KB microcontroller SRAM.
3. **Why that matters (`boundary_constraint` limit):** Microcontrollers have no gigabyte DRAM to spill into; if even one early layer's input plus output activation map exceeds fixed on-chip SRAM, the entire model crashes out of memory.
4. **Simple picture:** Picture painting a huge mural on a tiny workbench: you cannot unroll the whole canvas at once, so you unroll one small square patch at a time, finish the early coats, and roll it forward.
5. **Disproof test:** If an early high-resolution convolutional layer fits inside 256 KB SRAM using standard layer-by-layer execution without patch slicing or shrinking input resolution, then peak activation memory is not the binding boundary.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `shelf`, `desk`, `peak`, `patch`, `crash`, `fit`
- **Question & purpose:** Why does a tiny neural network that easily fits in a microcontroller's storage still crash when it tries to run?
- **Plain answer:** A microcontroller has a larger storage shelf for weights but a tiny working desk for live sketches. Early image layers draw huge temporary sketches that overflow the desk and crash the run. Working on one small image patch at a time shrinks the peak sketch so everything can fit.
- **Answer-changing condition:** If the image resolution is already tiny or the chip has megabytes of working memory, full-frame layer-by-layer execution fits without patch slicing.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Editing a giant panoramic photo on a phone with almost no free RAM by cropping and filtering one strip at a time instead of loading the full uncompressed canvas.
- **What the analogy does NOT preserve:** In a neural network, convolutional kernels have overlapping receptive fields across patch borders, so patch-based execution either recomputes border pixels or redistributes receptive fields to avoid heavy overlap.
- **Unfamiliar transfer puzzle:** An IoT sensor chip has 1 MB Flash and 256 KB SRAM. A quantized model's weights take only 300 KB, yet inference crashes on layer 2. Explain why it fails and how to fix it without losing input resolution.
- **Same mechanism:** Both cases hit boundary_constraint: peak live activation memory of early high-resolution layers violates the hard 256 KB SRAM ceiling even when weights fit in Flash.

### Transfer Rubric

- **Strong:** Distinguishes Flash (static weight storage) from SRAM (peak live activation memory), identifies early-layer activation overflow, and proposes patch-based execution (MCUNetV2) or memory-aware search (TinyNAS).
- **Partial:** Recognizes that intermediate activations exceed SRAM even though weights fit in Flash, without naming patch-based slicing or receptive-field redistribution.
- **Misconception:** Tries to prune or quantize weights further from 300 KB to 150 KB, which shrinks Flash usage while leaving the layer-2 SRAM activation crash unchanged.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Peak Activation Memory (SRAM Wall)** | The largest temporary sketch that must sit on the chip's tiny working desk at once |
| **Patch-Based Inference (MCUNetV2)** | Running early layers on one small spatial patch at a time so the peak sketch shrinks |
| **TinyNAS (Two-Stage Memory-Aware NAS)** | Shaping the search space to match the chip's exact SRAM and Flash boundaries before searching |

### Evidence Boundaries

- **Boundaries:** Lecture 10 establishes the Flash vs SRAM imbalance on MCUs, TinyNAS two-stage search, and MCUNetV2 patch-based scheduling; Lab 3 applies MCUNet NAS to VWW.
- **Verification script:** `none`
- **Source spans:**
  - Lec10 Slides 19-68: Running CNNs on Microcontrollers, MCUNet System-Algorithm Co-design, TinyNAS, MCUNetV2 Patch-based Inference
