# mit-65940-efficient-ai-concepts-research — Why can deleting half the weights in a neural network fail to make it run any faster?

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
## Mathematical Derivations & Hardware Equations
1. **Synapse Importance Criteria (Lec 3):**
   - **Magnitude Pruning:** Keep weights with largest `|W_ij|` (unstructured) or L1/L2 norm `||W_{c,:,:,:}||_p` (channel pruning).
   - **Second-Order Pruning (OBD / OBS):** Taylor-expanding loss around converged `w*` (`∇L ≈ 0`):
     `ΔL ≈ (1/2) δw^T H δw`.
     Under diagonal Hessian (OBD): saliency `s_i = (1/2) w_i^2 H_ii`.
     Under full inverse Hessian (OBS): removing `w_q` incurs `s_q = w_q^2 / (2 [H^{-1}]_{qq})` and optimal compensation `δw = -(w_q / [H^{-1}]_{qq}) H^{-1}_{:,q}`.
2. **Automated Ratio Search (AMC / NetAdapt, Lec 4):**
   - Uniform pruning hurts bottleneck layers disproportionately; AMC frames per-layer sparsity `a_t ∈ [0, 1]` as a continuous RL action subject to hard latency/FLOP constraint `Σ_t FLOPs(a_t) <= Budget`.
3. **Sparse Storage & Hardware Execution Cost:**
   - **50% Unstructured CSR (4096×4096 FP16):** `0.5 * 16.78M * (2B val + 4B col_idx) ≈ 48.0 MB` (larger than 32.0 MB dense FP16!) plus uncoalesced indirect loads.
   - **2:4 Structured Sparsity:** At most 2 non-zeros per 4 contiguous elements → exact `2`-bit index per non-zero (`0.25B` metadata): `0.5 * 16.78M * 2.25B = 18.0 MB` (`43.8%` smaller than dense) with hardware `2×` Sparse Tensor Core MMA.

---

# Why can deleting half the weights in a neural network fail to make it run any faster?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** zero, pattern, skip, map, row, fast

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does removing half of a model's weights at random often leave real GPU speed unchanged or even slower?

Deleting weights at random scatters zeros across every row. To skip those zeros, the chip must read a bulky map of where each live number hides, breaking fast row reads. Using a neat repeating pattern lets hardware skip zeros cleanly and stay fast, unless custom sparse chips decode scattered tables directly.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Moving from arbitrary fine-grained unstructured pruning to structured channel pruning and hardware-aligned 2:4 N:M sparsity paired with automated per-layer ratio search (AMC/NetAdapt) and sparse MMA engines.
2. **Why it helps:** Enforcing two non-zero weights in every group of four packs values with tiny 2-bit index masks and streams contiguous rows into Sparse Tensor Cores without pointer chasing.
3. **Why that matters:** Randomly scattered zeros force heavy CSC/CSR pointer lookups and irregular memory fetches that break GPU memory coalescing and SIMD lockstep execution.
4. **Simple picture:** Picture leaving half the seats empty at random across ten buses versus canceling five whole buses: random empty seats still force drivers to haul all ten heavy buses down the road.
5. **What would disprove it:** If a commodity GPU executes a 50% randomly pruned matrix faster than a 2:4 structured matrix of equal size without custom sparse hardware, then irregular indexing is not the limiting penalty.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Whiting out random words across a textbook versus tearing out whole unnecessary chapters: blank spots scattered on every page barely cut page-turning time.
- **Where the analogy breaks:** Human eyes skip blank words effortlessly, whereas GPU SIMD warps execute in lockstep and stall an entire lane group if even one thread still holds a non-zero weight.
- **Boundary / counterexample:** Above ~90% extreme sparsity or on custom sparse accelerators (like EIE) that decode compressed columns in silicon, unstructured skipping can recover real speedups.
- **Transfer puzzle:** An edge team prunes 60% of individual weights in a speech model with intact accuracy, yet mobile inference latency gets 8% slower. *Predict why pruning even further to 70% randomly will likely fail, and name the pruning change that cuts real phone latency.*
  - *Strong answer:* Explains irregular sparsity adds index lookup overhead and breaks SIMD vectorization; recommends structured channel/filter pruning or hardware-supported 2:4 N:M sparsity.
  - *Common misconception:* Assumes cutting more random weights automatically produces proportional wall-clock speedup.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **2:4 N:M Structured Sparsity** (A repeating pattern keeping at most two live weights in every group of four), **AMC / NetAdapt Ratio Search** (Automatically picking how much to trim each layer by real device latency), **CSC/CSR Index Overhead** (The bulky pointer map required to locate scattered non-zero weights)
- **Source:** `research/deep-surveys/pruning-and-hardware-sparsity.md` (SHA-256: `b4d6b57cd047b461…`)
- **What proof does not establish:** Lectures 3-4 establish pruning granularities, ratio search, and sparse hardware mechanics; recovery accuracy at high sparsity still depends on task and fine-tuning budget.
