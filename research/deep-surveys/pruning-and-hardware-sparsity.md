# Wave 1 · Pillar 2: Neural Network Pruning, Ratio Search & Hardware Sparsity

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-03.txt` (71 slides) — SHA-256 `d4703d158d7764ca…`
- `raw-material/slides/text/lec-04.txt` (119 slides) — SHA-256 `7c332be00382da41…`
- `analysis/lectures/lec-03.md` — SHA-256 `1d7c471d8f4c9e2d…`
- `analysis/lectures/lec-04.md` — SHA-256 `eb023d3666a2b525…`
- `analysis/why-ladder/structured-nm-pruning-sparse-hardware.json` — SHA-256 `49d45d0a82fbba59…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 3 and 4 (and Lab 2: Pruning).
- **Lecture 3 (`lec-03.txt`):** Classifies pruning granularities from fine-grained unstructured weights through pattern, vector, kernel, and coarse channel pruning; compares synapse selection criteria (magnitude, scaling-based, second-order OBD/OBS, percentage-of-zero, and regression-based).
- **Lecture 4 (`lec-04.txt`):** Covers layer-wise pruning ratio discovery (sensitivity analysis, AMC automatic pruning, NetAdapt), iterative pruning and fine-tuning, and hardware/system support for sparsity (EIE, CSC/CSR compressed storage, 2:4 sparse MMA, weight-stationary execution, and TorchSparse).

## First-Principles Causal Chain
1. Arbitrary fine-grained pruning deletes individual weights across rows, leaving scattered zeros.
2. Skipping scattered zeros requires bulky CSC/CSR pointer maps and irregular indirect memory fetches, which break GPU memory coalescing and SIMD lockstep execution.
3. Constraining zeros to hardware-aligned 2:4 N:M blocks (2-bit index mask per 4 weights) or coarse whole channels preserves contiguous streaming and unlocks Sparse Tensor Core MMA speedup.

## Evidence Boundaries
Lectures 3 and 4 cover pruning granularities, automated ratio search (AMC/NetAdapt), and hardware sparsity engines (EIE, 2:4 MMA); irregular CSR overhead vs. 2:4 structured speedup is modeled deterministically in `labs/lab02_pruning_and_hardware_sparsity.py`.
