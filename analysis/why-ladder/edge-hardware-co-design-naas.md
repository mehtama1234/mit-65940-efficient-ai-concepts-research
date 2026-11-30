# Joint Model-Accelerator Co-Design (NAAS & Depthwise Primitives)

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:edge-hardware-co-design-naas`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-08.txt`
- **SHA-256:** `e55c56572dad54e113ca3379b8511079325d3cb1344fbd7caf3f5dca1a928bcc`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Co-searching neural network architecture choices (depthwise separable blocks, channel widths, kernel sizes) together with accelerator hardware parameters (PE array shape, buffer sizes, dataflow mapping) in one joint loop (NAAS).
2. **Why it helps:** Aligning layer tensor dimensions and channel counts with the accelerator's array width and on-chip buffer size prevents partially empty compute arrays and unnecessary off-chip spills.
3. **Why that matters (`boundary_constraint` limit):** Optimizing a network for generic FLOPs on a fixed chip leaves hardware array dimensions and memory hierarchy mismatched to the workload, wasting silicon area and energy.
4. **Simple picture:** Picture designing shipping containers and cargo ships together: if boxes are an odd width that leaves a third of every ship bay empty, shrinking the boxes slightly wastes space unless ship bays and boxes match.
5. **Disproof test:** If searching the neural network and the accelerator architecture separately achieves the exact same latency-energy frontier as joint co-search, then cross-boundary coupling between model dimensions and hardware array geometry is negligible.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `box`, `bay`, `fit`, `match`, `waste`, `together`
- **Question & purpose:** Why does designing the neural network and the AI chip separately leave speed and battery life on the table?
- **Plain answer:** A chip has fixed grid bays and small local storage, while a network picks box sizes for its layers. When teams pick them separately, awkward box sizes leave half the chip bays empty and waste energy. Designing both together makes the layer sizes match the chip's exact layout.
- **Answer-changing condition:** If the hardware chip is already fabricated and fixed in silicon, you can only adapt the network and compiler schedule to fit its existing bays.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Designing a kitchen's cabinets and storage bins together so every shelf fills edge-to-edge with zero dead gaps.
- **What the analogy does NOT preserve:** Kitchen shelves only care about static volume, whereas AI accelerators also depend on dataflow scheduling (weight-stationary vs output-stationary) and layer-to-layer activation reuse.
- **Unfamiliar transfer puzzle:** A custom silicon startup builds a 32x32 systolic array chip, then runs an off-the-shelf mobile network whose early layers have 18 channels. Utilization sits near 55%. How should co-design address this?
- **Same mechanism:** Both cases hit boundary_constraint: hardware array geometry imposes discrete tiling boundaries, so unaligned channel dimensions leave compute lanes idle.

### Transfer Rubric

- **Strong:** Points out the mismatch between 18 channels and the 32-wide array boundary; recommends aligning channel counts to multiples of array width (or co-searching array dimensions and dataflow alongside the model).
- **Partial:** Notes that 18 does not divide 32 cleanly and wastes lanes, without connecting to joint model-hardware co-design or dataflow mapping.
- **Misconception:** Assumes increasing the network's depth or pruning individual weights inside the 18 channels will fix the 32-wide array underutilization.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Neural Accelerator Architecture Search (NAAS)** | Searching neural network layer shapes and chip bay/buffer layouts together in one loop |
| **Depthwise Separable Convolution** | Splitting spatial filtering and channel mixing into two smaller steps that trade arithmetic for memory reuse |
| **Array Utilization / Mapping Dataflow** | How cleanly a layer's box dimensions fill the chip's physical compute grid without idle bays |

### Evidence Boundaries

- **Boundaries:** Lectures 7 and 8 cover depthwise/inverted-bottleneck primitives and NAAS joint architecture-accelerator co-search; physical silicon tape-out costs are outside lecture scope.
- **Verification script:** `none`
- **Source spans:**
  - Lec07 Slides 5-35: Recap Primitive Operations, Depthwise/Group Convolution, Classic Building Blocks
  - Lec08 Slides 80-97: Neural Accelerator Architecture Search (NAAS)
