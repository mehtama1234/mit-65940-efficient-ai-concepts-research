# Wave 2 · Pillar 8: Efficient ViTs/Diffusion (DC-AE, SANA, W4A4) & 3D Distributed Training

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `feedback_or_delay`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-16.txt` (109 slides) — SHA-256 `26100c235612fb1f…`
- `raw-material/slides/text/lec-17.txt` (77 slides) — SHA-256 `0516a414a805d253…`
- `raw-material/slides/text/lec-18.txt` (83 slides) — SHA-256 `69c96fc591c43bed…`
- `raw-material/slides/text/lec-19.txt` (103 slides) — SHA-256 `9354f731879f050f…`
- `analysis/why-ladder/efficient-vit-and-diffusion-acceleration.json` — SHA-256 `03ea66e1f07a414d…`
- `analysis/why-ladder/distributed-parallelism-dp-tp-pp-zero.json` — SHA-256 `551788f7f4ea6958…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 16, 17, 18, and 19.
- **Lecture 16 (`lec-16.txt`):** High-resolution dense ViTs, Window Attention, EfficientViT-SAM, SparseViT, locality-aware parallel decoding, VAR, and HART hybrid autoregressive-diffusion generation.
- **Lecture 17 (`lec-17.txt`):** DDPM, Latent Diffusion, Deep Compression Autoencoder (DC-AE 32x-64x), SANA linear-attention image generation, SANA-Video, ForeAct, and LongLive 2.0.
- **Lecture 18 (`lec-18.txt`):** Sparse VideoGen, Radial Attention for long video diffusion, W4A4 quantization (SVDQuant) with outlier smoothing/low-rank branches, and progressive residual quantization.
- **Lecture 19 (`lec-19.txt`):** Data, Tensor, Pipeline, and Sequence Parallelism; Parameter Server vs. Ring/Recursive-Halving All-Reduce; and ZeRO-1/2/3 & FSDP sharding.

## First-Principles Causal Chain
1. High-resolution visual generation multiplies tens of thousands of spatial-temporal tokens by dozens of denoising steps; DC-AE latent compression, linear/radial sparse attention, and W4A4 low-rank outlier absorption remove the quadratic token-and-bit bottleneck.
2. Scaling frontier models beyond one GPU hits interconnect synchronization delay and pipeline idle bubbles `(p-1)/(m+p-1)`.
3. Placing Tensor Parallelism on fast intra-node NVLink, sharding redundant states via ZeRO/FSDP, and feeding many microbatches into Pipeline Parallelism keeps multi-GPU clusters compute-productive.

## Evidence Boundaries
Lectures 16-19 cover visual/diffusion acceleration and 3D distributed training; both DC-AE quadratic token-cost reduction and pipeline bubble / ZeRO memory sharding are modeled in `labs/lab08_efficient_vits_diffusion_and_distributed_training.py`.
## Mathematical Derivations & Hardware Equations
1. **DC-AE Spatial Compression & Linear Attention (Lec 16–17):**
   - For an `H × W` image (`1024 × 1024`), spatial downsample factor `f` yields `N = (H/f)(W/f)` tokens.
   - Standard `f = 8` VAE: `N = 16,384` tokens (`N^2 = 2.68 × 10^8` attention pairs).
   - `f = 32` DC-AE (SANA): `N = 1,024` tokens (`N^2 = 1.05 × 10^6` pairs) — **`256×` quadratic attention reduction** (`(32/8)^4 = 256`), plus ReLU linear attention `φ(Q)(φ(K)^T V)` reducing `O(N^2 d)` to `O(N d^2)`.
2. **SVDQuant W4A4 Low-Rank Outlier Absorption (Lec 18):**
   - Decompose smoothed weight `W_hat ≈ L_1 L_2 + R`, where `L_1 L_2` is a rank-`r` (e.g. `r = 16`) FP16 branch absorbing extreme outlier components and residual `R = W_hat - L_1 L_2` quantizes cleanly to INT4:
     `Y ≈ (X L_1) L_2 + Q_4(X) Q_4(R)`.
3. **3D Distributed Parallelism & Pipeline Bubble (Lec 19):**
   - Pipeline bubble fraction for `p` stages and `m` microbatches: `F_bubble = (p - 1) / (m + p - 1)` (`63.64%` idle at `p=8, m=4` → `17.95%` at `m=32`).
   - Ring All-Reduce bandwidth volume per GPU across `N` GPUs for message size `M`: `2 (N - 1) / N * M` (bandwidth-optimal, latency `2(N-1) α`), vs. Recursive-Halving All-Reduce (`2 log_2(N) α` latency).
   - ZeRO memory per GPU across `N` data-parallel ranks: Baseline `16P`, ZeRO-1 `4P + 12P/N`, ZeRO-2 `2P + 14P/N`, ZeRO-3 `16P/N`.
