# Unstructured Pruning Adds Pointer Overhead While Hardware-Aligned 2:4 Sparsity Cuts Memory and Speeds Math

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does deleting half of the individual weights in a neural network often make the program larger in memory and slower on a real chip than keeping all of them?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-03.txt` (71 slides) — SHA-256 `d4703d158d7764ca…`
- `raw-material/slides/text/lec-04.txt` (119 slides) — SHA-256 `7c332be00382da41…`
- `analysis/lectures/lec-03.md` — SHA-256 `1d7c471d8f4c9e2d…`
- `analysis/lectures/lec-04.md` — SHA-256 `eb023d3666a2b525…`
- `analysis/why-ladder/structured-nm-pruning-sparse-hardware.json` — SHA-256 `49d45d0a82fbba59…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 3 and 4 (and Lab 2 on pruning).

- **Lecture 3 (`raw-material/slides/text/lec-03.txt`):** Classifies pruning granularities from individual weights through patterns, vectors, filter blocks, and whole channels; compares weight selection rules (magnitude, scaling-based, second-order OBD/OBS, percentage-of-zero, and regression-based).
- **Lecture 4 (`raw-material/slides/text/lec-04.txt`):** Covers layer-wise pruning ratio discovery (sensitivity checks, AMC automated ratio search, NetAdapt), iterative pruning and post-pruning recovery training, and chip support for sparsity (EIE, CSC/CSR compressed index tables, 2:4 sparse matrix units, weight-stationary dataflow, and TorchSparse).

## First-Principles Causal Chain

1. Arbitrary weight-by-weight pruning deletes individual numbers across rows, leaving scattered zeros.
2. Skipping scattered zeros requires bulky CSC/CSR index tables and irregular indirect memory fetches, which break contiguous GPU memory reads and lockstep vector math.
3. Constraining zeros to hardware-aligned 2:4 blocks (two non-zeros in every four contiguous weights, needing only a 2-bit index mask per weight) or removing whole channels preserves contiguous streaming and enables `2×` sparse matrix math units.

## Evidence Boundaries

Lectures 3 and 4 cover pruning granularities, automated ratio search (AMC and NetAdapt), and sparse hardware engines (EIE and 2:4 sparse matrix units). Irregular CSR index overhead versus 2:4 structured speedup is modeled deterministically in `labs/lab02_pruning_and_hardware_sparsity.py`.

## Mathematical Derivations & Hardware Equations

1. **Weight Importance Rules (Lecture 3):**
   - **Magnitude Pruning:** Keep weights with largest `|W_ij|` (individual weights) or L1/L2 norm `||W_{c,:,:,:}||_p` (whole channels).
   - **Second-Order Pruning (OBD / OBS):** Expanding loss around converged `w*` (`∇L ≈ 0`):
     `ΔL ≈ (1/2) δw^T H δw`.
     Under diagonal curvature (OBD): saliency `s_i = (1/2) w_i^2 H_ii`.
     Under full inverse curvature (OBS): removing `w_q` incurs `s_q = w_q^2 / (2 [H^{-1}]_{qq})` and optimal adjustment `δw = -(w_q / [H^{-1}]_{qq}) H^{-1}_{:,q}`.
2. **Automated Ratio Search (AMC / NetAdapt, Lecture 4):**
   - Uniform pruning hurts tight bottleneck layers disproportionately; AMC chooses per-layer sparsity `a_t ∈ [0, 1]` as a continuous search action subject to a hard latency or operation budget `Σ_t FLOPs(a_t) <= Budget`.
3. **Sparse Storage & Hardware Execution Cost:**
   - **50% Unstructured CSR (4096×4096 16-bit floats):** `0.5 * 16.78M * (2B value + 4B col_idx) ≈ 48.02 MB` (larger than `32.0 MB` dense 16-bit storage!) plus scattered indirect loads (`0.91×` effective speed).
   - **2:4 Structured Sparsity:** At most 2 non-zeros per 4 contiguous numbers → exact `2`-bit index per non-zero (`0.25B` metadata): `0.5 * 16.78M * 2.25B = 18.0 MB` (`43.8%` smaller than dense) with `1.72×` effective speedup on sparse matrix hardware.
