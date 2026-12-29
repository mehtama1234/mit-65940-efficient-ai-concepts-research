# mit-65940-efficient-ai-concepts-research — Collection: research-deep-surveys

> Auto-compiled by Signal-Desk Backfill Engine (`2026-12-28`) | Files: 12

## Source: `research/deep-surveys/distributed-training-and-zero-fsdp.md`

# Ring Collective Communication and Full State Sharding Eliminate Central Bottlenecks Across 64 GPUs

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `feedback_or_delay`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does a central parameter server choke as GPU count grows, and how do Ring All-Reduce and ZeRO-3/FSDP shrink per-GPU state 64× across 64 GPUs?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-19.txt` (103 slides) — SHA-256 `9354f731879f050f…`
- `analysis/lectures/lec-19.md` — SHA-256 `63a7ccf6c6743bec…`
- `analysis/why-ladder/distributed-parallelism-dp-tp-pp-zero.json` — SHA-256 `551788f7f4ea6958…`

## Scope & Local Evidence

Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 19 (`raw-material/slides/text/lec-19.txt`, 103 slides, and `analysis/lectures/lec-19.md`).

- Covers Data Parallelism (DP), Intra-Layer Matrix Splitting (TP), Pipeline Parallelism (PP), Sequence Parallelism (SP), Parameter Server versus Ring and Recursive-Halving All-Reduce, and **ZeRO-1 / ZeRO-2 / ZeRO-3 / FSDP** memory-state sharding.

## First-Principles Causal Chain

1. Standard Data Parallelism keeps a full copy of 16-bit weights, 16-bit gradients, 32-bit master weights, and Adam optimizer states (`16P` bytes, or `1,120.0 GB` for a 70B model) on every single GPU, overflowing 80 GB chips.
2. Sending every worker's gradients through a single Parameter Server creates an `N×` bandwidth bottleneck (`65.02×` worse at `N = 64` GPUs), whereas Ring All-Reduce spreads communication evenly across all peers so per-link volume stays bounded below `2 M / B`.
3. Sharding optimizer states, gradients, and weights across all `N` workers (`ZeRO-3 / FSDP`) shrinks per-GPU memory linearly by `N×` (`1,120.0 GB` → `17.5 GB` across 64 GPUs), while feeding `m >= 6 p` microbatches into pipeline stages keeps idle bubbles below `15%`.

## Mathematical Derivations & Hardware Equations

1. **Collective Communication Complexity (`N` GPUs, message size `M`, link bandwidth `B`, latency `α`):**
   - **Parameter Server:** `T_PS = 2 N M / B` (bottlenecked at central server, scales linearly with `N`; `65.02×` slower bandwidth scaling at `N = 64`).
   - **Ring All-Reduce:** `T_ring = 2 (N - 1) α + 2 ((N - 1) / N) (M / B)` — bandwidth term stays constant (`< 2 M / B`) as `N → ∞`, ideal for large gradient arrays.
   - **Recursive-Halving / Doubling All-Reduce:** `T_rh = 2 log_2(N) α + 2 ((N - 1) / N) (M / B)` — logarithmic latency for small and medium arrays.
2. **ZeRO / FSDP Memory Sharding per GPU (`P` params, `N` GPUs):**
   - Standard DP (redundant copies): `16 P` bytes (`2P` weights + `2P` grads + `12P` 32-bit master/Adam; `1,120.0 GB` for 70B).
   - **ZeRO-1** (shard optimizer): `4P + 12P/N` (`293.1 GB` at `N = 64`).
   - **ZeRO-2** (shard optimizer + grads): `2P + 14P/N` (`155.3 GB` at `N = 64`).
   - **ZeRO-3 / FSDP** (shard optimizer + grads + weights): `16P/N` (linear `N×` memory reduction: `17.5 GB` at `N = 64`).
3. **Pipeline Parallelism Bubble Fraction:**
   - For `p` pipeline stages and `m` microbatches: `F_bubble = (p - 1) / (m + p - 1)`. At `p = 8`, `m = 4` yields a `63.64%` idle bubble, while `m = 48` shrinks the bubble to `12.73%`.

## Evidence Boundaries

Lecture 19 covers DP, TP, PP, SP, collective communication, and ZeRO/FSDP. Ring versus Parameter-Server bandwidth scaling (`65.02×`), ZeRO-1/2/3 memory per GPU (`1,120.0 GB` → `17.5 GB`), and pipeline bubble curves (`63.64%` → `12.73%`) are verified in `labs/lab11_distributed_training_and_zero_fsdp.py`.

## Source: `research/deep-surveys/efficient-vits-and-visual-autoregression.md`

# Linear ReLU Attention and Coarse-to-Fine Scale Prediction Remove Quadratic Costs in High-Resolution Vision

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does standard softmax attention slow to a crawl on 1024×1024 images, and how do ReLU linear grouping and coarse-to-fine scale prediction cut math operations 64× and sequential steps 102×?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-16.txt` (109 slides) — SHA-256 `26100c235612fb1f…`
- `analysis/lectures/lec-16.md` — SHA-256 `ecdcc8bf4837ba86…`
- `analysis/why-ladder/efficient-vit-and-diffusion-acceleration.json` — SHA-256 `03ea66e1f07a414d…`

## Scope & Local Evidence

Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 16 (`raw-material/slides/text/lec-16.txt`, 109 slides, and `analysis/lectures/lec-16.md`).

- Covers high-resolution dense prediction bottlenecks, Window Attention, **EfficientViT-SAM** (ReLU linear attention accelerating Segment Anything without accuracy loss), **SparseViT**, locality-aware parallel decoding, **VAR** (next-scale visual generation), and **HART** (Hybrid Next-Scale + Diffusion visual generation).

## First-Principles Causal Chain

1. Standard softmax attention compares every image patch against every other patch (`O(N^2 d)`), which explodes on high-resolution images (`N = 4,096` patches at `1024×1024`) and requires hardware-unfriendly exponentials.
2. Replacing `exp(q · k)` with `ReLU(q) ReLU(k)^T` lets us multiply `ReLU(K)^T V` first, collapsing complexity from `O(N^2 d)` to `O(N d^2)` (`64.01×` fewer math operations at `N = 4096, d = 64`).
3. For image generation, predicting one raster patch at a time takes `1,024` sequential steps on a `32×32` grid; predicting coarse-to-fine resolution scales (`VAR`) finishes in `10` parallel steps (`102.4×` fewer sequential steps), while `HART` adds a lightweight residual diffusion head to recover fine continuous detail.

## Mathematical Derivations & Hardware Equations

1. **Softmax Attention vs. ReLU Linear Attention (EfficientViT):**
   - Standard softmax attention: `O_i = (Σ_j exp(Q_i K_j^T / √d) V_j) / (Σ_j exp(Q_i K_j^T / √d))` — requires `O(N^2 d)` time and memory (`N = H W / p^2`).
   - ReLU Linear Attention replaces `exp(q·k)` with `φ(q) φ(k)^T` (`φ = ReLU`):
     `O = φ(Q) (φ(K)^T V) / (φ(Q) Σ_j φ(K_j)^T)`.
   - Computing `φ(K)^T V ∈ R^{d×d}` first changes complexity from `O(N^2 d)` to `O(N d^2)` — at `1024×1024` (`p = 16`, `N = 4096`, `d = 64`), math operations drop **`64.01×`** (`2147.48M` down to `33.55M` multiply-accumulates) while removing hardware-unfriendly softmax exponentials.
2. **Next-Scale Visual Generation (VAR) & HART:**
   - Raster-scan next-patch generation requires `O(N)` sequential steps (`1,024` steps for `32×32` patches).
   - VAR predicts coarse-to-fine resolution scales (`1×1 → 2×2 → ... → 32×32`) in only `10` parallel steps (`102.4×` step reduction), while **HART** adds a lightweight residual diffusion head to recover fine continuous detail lost by discrete codebook encoders.

## Evidence Boundaries

Lecture 16 covers EfficientViT-SAM, SparseViT, VAR, and HART. Quadratic-to-linear attention operation scaling across image resolutions (`64.01×`) and VAR step reduction (`102.4×`) are verified in `labs/lab10_efficient_vits_and_visual_autoregression.py`.

## Source: `research/deep-surveys/efficient-vits-diffusion-and-distributed-training.md`

# Deep Spatial Compression and Microbatch Scheduling Remove Quadratic Visual Costs and Cluster Bubbles

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `feedback_or_delay`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does generating high-resolution images and videos stall both single-chip math units and multi-GPU training clusters, and how do 32× spatial compression and deep microbatching remove both stalls?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-16.txt` (109 slides) — SHA-256 `26100c235612fb1f…`
- `raw-material/slides/text/lec-17.txt` (77 slides) — SHA-256 `0516a414a805d253…`
- `raw-material/slides/text/lec-18.txt` (83 slides) — SHA-256 `69c96fc591c43bed…`
- `raw-material/slides/text/lec-19.txt` (103 slides) — SHA-256 `9354f731879f050f…`
- `analysis/why-ladder/efficient-vit-and-diffusion-acceleration.json` — SHA-256 `03ea66e1f07a414d…`
- `analysis/why-ladder/distributed-parallelism-dp-tp-pp-zero.json` — SHA-256 `551788f7f4ea6958…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 16, 17, 18, and 19.

- **Lecture 16 (`raw-material/slides/text/lec-16.txt`):** High-resolution dense vision models, Window Attention, EfficientViT-SAM, SparseViT, locality-aware parallel decoding, VAR, and HART hybrid scale-and-diffusion generation.
- **Lecture 17 (`raw-material/slides/text/lec-17.txt`):** Denoising diffusion (DDPM), Latent Diffusion, Deep Compression Autoencoder (DC-AE 32×–64×), SANA linear-attention image generation, SANA-Video, ForeAct, and LongLive 2.0.
- **Lecture 18 (`raw-material/slides/text/lec-18.txt`):** Sparse VideoGen, Radial Attention for long video diffusion, 4-bit weight and activation packing (SVDQuant) with outlier smoothing and low-rank branches, and progressive residual rounding.
- **Lecture 19 (`raw-material/slides/text/lec-19.txt`):** Data, Intra-Layer Matrix-Split (TP), Pipeline, and Sequence Parallelism; Parameter Server versus Ring and Recursive-Halving All-Reduce; and ZeRO-1/2/3 and FSDP state sharding.

## First-Principles Causal Chain

1. High-resolution visual generation multiplies tens of thousands of spatial-temporal image patches by dozens of denoising steps; DC-AE latent compression, linear or radial sparse attention, and 4-bit low-rank outlier absorption remove the quadratic patch-and-bit bottleneck.
2. Scaling frontier models beyond one GPU hits interconnect synchronization delay and pipeline idle bubbles `(p - 1) / (m + p - 1)`.
3. Placing intra-layer splits on fast intra-node NVLink, sharding redundant states via ZeRO/FSDP, and feeding many microbatches into Pipeline Parallelism keeps multi-GPU clusters compute-productive.

## Evidence Boundaries

Lectures 16–19 cover visual and diffusion acceleration alongside 3D distributed training. Both DC-AE quadratic attention-pair reduction (`256×` at `1024px`) and pipeline bubble collapse (`63.64%` down to `17.95%` at `p = 8, m = 32`) are modeled in `labs/lab08_efficient_vits_diffusion_and_distributed_training.py`.

## Mathematical Derivations & Hardware Equations

1. **DC-AE Spatial Compression & Linear Attention (Lectures 16–17):**
   - For an `H × W` image (`1024 × 1024`), spatial downsample factor `f` yields `N = (H/f)(W/f)` image patches.
   - Standard `f = 8` autoencoder: `N = 16,384` patches (`N^2 = 2.68 × 10^8` attention pairs).
   - `f = 32` DC-AE (SANA): `N = 1,024` patches (`N^2 = 1.05 × 10^6` pairs) — **`256×` quadratic attention reduction** (`(32/8)^4 = 256`), plus ReLU linear attention `φ(Q)(φ(K)^T V)` reducing `O(N^2 d)` to `O(N d^2)`.
2. **SVDQuant 4-Bit Low-Rank Outlier Absorption (Lecture 18):**
   - Decompose smoothed weight `W_hat ≈ L_1 L_2 + R`, where `L_1 L_2` is a rank-`r` (e.g. `r = 16`) 16-bit branch absorbing extreme outlier components and residual `R = W_hat - L_1 L_2` rounds cleanly to 4-bit integers:
     `Y ≈ (X L_1) L_2 + Q_4(X) Q_4(R)`.
3. **3D Distributed Parallelism & Pipeline Bubble (Lecture 19):**
   - Pipeline bubble fraction for `p` stages and `m` microbatches: `F_bubble = (p - 1) / (m + p - 1)` (`63.64%` idle at `p=8, m=4` → `17.95%` at `m=32`).
   - Ring All-Reduce bandwidth volume per GPU across `N` GPUs for message size `M`: `2 (N - 1) / N * M` (bandwidth-optimal, latency `2(N-1) α`), versus Recursive-Halving All-Reduce (`2 log_2(N) α` latency).
   - ZeRO memory per GPU across `N` data-parallel ranks: Baseline `16P`, ZeRO-1 `4P + 12P/N`, ZeRO-2 

## Source: `research/deep-surveys/hardware-aware-nas-and-tinyml-sram.md`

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
   - **MCUNetV2 Patch-Based Execution:** Splits the first `k` high-resolution stages into `P × P` spatial tiles (`P = 4`), executing all `k` stages per tile before merging at lower resolution: peak working memory drops from `1,568.0 KB → 128.0 KB` (`12.25×` reduction), with receptive-field redistribution mi

## Source: `research/deep-surveys/knowledge-distillation-and-netaug.md`

# Soft Teacher Scores and Auxiliary Training Width Transfer Extra Capacity Into Tiny Models Without Test-Time Cost

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `sample_support`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why do hard one-hot class labels starve small models of learning signal, and why does embedding a tiny network inside wider auxiliary networks during training boost accuracy with zero test-time operations?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-09.txt` (84 slides) — SHA-256 `0d3e731c48702e05…`
- `analysis/lectures/lec-09.md` — SHA-256 `dcc83996a93da3c6…`
- `analysis/why-ladder/knowledge-student copying-capacity-transfer.json` — SHA-256 `26452224fcd5d565…`

## Scope & Local Evidence

Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 9 (`raw-material/slides/text/lec-09.txt`, 84 slides, and `analysis/lectures/lec-09.md`).

- Covers logit-based and feature-based teacher-to-student transfer, Born-Again self-transfer, capacity transfer for object detection, semantic segmentation, and language/vision-language compression, plus **NetAug** (network augmentation for tiny models).

## First-Principles Causal Chain

1. One-hot ground-truth labels put 100% of probability mass on one class and zero everywhere else, erasing all information about which wrong classes resemble the target.
2. Raising teacher softmax temperature `T` softens peaked predictions so near-miss cousin classes carry rich relative similarity signal (`44.07%` cousin mass at `T = 4` vs. `0%` in hard labels).
3. Meanwhile, tiny models suffer from *underfitting* rather than overfitting; embedding the tiny model inside wider auxiliary supernetworks during training (`NetAug`) supplies extra gradient capacity during training and drops away completely at test time (`0.0%` extra operations).

## Mathematical Derivations & Hardware Equations

1. **Temperature-Scaled Soft Targets (Dark Signal):**
   - Softened probability at temperature `T > 1`: `p_i(T) = exp(z_i / T) / Σ_j exp(z_j / T)`.
   - Combined transfer objective:
     `L = (1 - λ) CE(y, p_S(1)) + λ T^2 distribution-drift(p_T(T) || p_S(T))`.
   - The `T^2` factor restores gradient magnitude because `∂p_i(T)/∂z_i` scales as `1/T`.
   - In the high-`T` limit (`T >> |z|`), distribution-drift matching reduces to matching zero-mean raw choice scores `||z_T - z_S||_2^2`, exposing rich inter-class similarity ratios erased by one-hot labels (`0.504` bits at `T = 1` → `1.798` bits at `T = 4`).
2. **NetAug (Reverse Dropout for Tiny Models):**
   - Tiny models suffer from *underfitting* rather than overfitting; traditional data augmentation or dropout hurts them.
   - NetAug embeds the tiny target model inside wider auxiliary supernetworks during training (`L_total = L_tiny + α L_aug_wide`), transferring extra gradient capacity without adding a single math operation or byte at test time.

## Evidence Boundaries

Lecture 9 establishes logit and feature transfer across vision and language models plus NetAug. Temperature-scaled soft-target entropy gain (`0.504` → `1.798` bits, `44.07%` near-miss cousin mass) and NetAug zero test-time overhead (`0.0%`) are verified in `labs/lab09_knowledge_distillation_and_netaug.py`.

## Source: `research/deep-surveys/llm-outlier-quantization-and-kv-paging.md`

# Migrating Activation Spikes Onto Weights and Paging Saved Notes Multiplies Language Model Serving Capacity

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why do 1% of internal signal channels break 4-bit language model compression, and why do contiguous chat-history reservations waste nearly two-thirds of fast GPU memory?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-12.txt` (87 slides) — SHA-256 `fc4b4b9c19d518e4…`
- `raw-material/slides/text/lec-13.txt` (83 slides) — SHA-256 `0b624a981a9bcd01…`
- `analysis/lectures/lec-12.md` — SHA-256 `257554e2b70082a7…`
- `analysis/lectures/lec-13.md` — SHA-256 `8138a041f43dfd8b…`
- `analysis/why-ladder/llm-outlier-number-rounding-awq-outlier-smoothing rounding.json` — SHA-256 `54ab899867daa467…`
- `analysis/why-ladder/paged-past-word note cache-and-serving-memory.json` — SHA-256 `ef9bf9292b18dfca…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lectures 12 and 13 (and Labs 4–5 on low-bit packing and laptop language model deployment).

- **Lecture 12 (`raw-material/slides/text/lec-12.txt`):** Covers word splitting, causal masking, prompt-reading versus step-by-step reply generation, saved key-value note growth, Multi-Query Attention (MQA), and multimodal language models.
- **Lecture 13 (`raw-material/slides/text/lec-13.txt`):** Diagnoses systematic activation spikes in large language models, derives outlier-smoothing rounding per-channel scale migration, Activation-Aware Weight Protection (AWQ), QServe (4-bit weights, 8-bit activations, 4-bit saved notes), PagedAttention block tables, parallel-sampling prefix sharing, and continuous batching.

## First-Principles Causal Chain

1. Step-by-step language model decoding is strictly limited by memory wire bandwidth and high-bandwidth memory capacity because every new word reads all stored weights plus the growing saved key-value history.
2. Naive 4-bit or 8-bit rounding fails on large language models because roughly 1% of activation channels carry 50×–100× spikes; outlier-smoothing rounding shifts scale onto matching weights while AWQ scales up activation-salient weight channels before rounding.
3. Contiguous max-length key-value reservations waste over 60% of high-bandwidth memory on unused future slots; PagedAttention splits saved notes into small non-contiguous blocks with copy-on-write prefix sharing to multiply concurrent serving capacity.

## Evidence Boundaries

Lectures 12–13 establish outlier-smoothing rounding, AWQ, QServe, and PagedAttention. Both outlier-smoothing rounding outlier error reduction (`28.82×`) and PagedAttention fragmentation collapse (`64.65%` down to `1.11%` waste, `2.8×` batch capacity) are verified in `labs/lab05_llm_outlier_quantization_and_kv_paging.py`.

## Mathematical Derivations & Hardware Equations

1. **outlier-smoothing rounding Equivalent Scale Migration (Lecture 13):**
   - For `Y = X W`, apply diagonal per-channel migration `s ∈ R^{C_in}`:
     `Y = (X diag(s)^(-1)) (diag(s) W) = X_hat W_hat`.
   - Optimal channel scale: `s_j = max(|X_j|)^α / max(|W_j|)^(1 - α)` (typically `α = 0.5`), folding `diag(s)^(-1)` into the preceding normalization layer for zero runtime overhead.
2. **AWQ Salient Weight Protection:**
   - Rounding weight `w` scaled by `s > 1` gives `Q(w s) / s * x`: rounding error shrinks by `1 / s` whenever `s > 1` does not overflow the group's max.
   - AWQ searches `s = s_X^α` (`α ∈ [0, 1]`) guided strictly by input activation magnitude `s_X = mean(|X|, dim=step)`, protecting the `~1%` salient channels without mixed-precision hardware stalls (`28.82×` lower 4-bit MSE in Lab 5: `0.08704` → `0.00302`).
3. **PagedAttention Block Table & Fragmentation Math:**
   - Contiguous reservation wastes `W_contig = 1 - mean(L_i) / L_max` (for `L_i ~ U[64, 1400], L_max = 2048`: `64.65%` wasted).
   - PagedAttention with block size `B = 16` wastes at most `(B - 1) / 2 ≈ 7.5` word slots per sequence (`1.11%` waste), yielding `2.8×` higher concurrent batch capacity plus copy-on-write prefix sharing across parallel samples.

## Source: `research/deep-surveys/llm-post-training-and-peft-adaptation.md`

# Freezing 4-Bit Base Weights and Training Thin Low-Rank Adapters Fits 32B Model Adaptation on One GPU

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `sample_support`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does adapting a 32-billion-parameter language model require 512 GB of memory when updating all weights, and how can a single 48 GB GPU run the same adaptation with zero extra inference delay?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-14.txt` (88 slides) — SHA-256 `95811b0141e99d64…`
- `analysis/lectures/lec-14.md` — SHA-256 `c435b925c9d066a0…`
- `analysis/why-ladder/efficient-llm-post-training-peft.json` — SHA-256 `fb4b93400827c360…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lecture 14 (`raw-material/slides/text/lec-14.txt` and `analysis/lectures/lec-14.md`).

- **Lecture 14 (`raw-material/slides/text/lec-14.txt`):** Covers human-preference alignment (RLHF), reinforcement learning workflows for reasoning models, parameter-efficient adapter training (BitFit, LoRA, QLoRA), vision-language models (VILA, VILA for Science, VILA-U), and prompt design for language and image-generation models.

## First-Principles Causal Chain

1. Updating every weight during post-training stores 32-bit master weights, gradients, and two Adam optimizer states (16 bytes per parameter), overflowing single-GPU memory and risking overfitting on small domain datasets.
2. Freezing base weights (packed into 4-bit NormalFloat under QLoRA) and optimizing thin low-rank adapter matrices (`Delta W = A B`) slashes optimizer and gradient memory by `10×–100×`.
3. After adaptation, `A B` folds directly into the frozen base weights for zero extra inference delay, while enabling multi-tenant adapter sharing and efficient reasoning and multimodal post-training.

## Evidence Boundaries

Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA. Full-model updating versus LoRA and QLoRA training memory (`512.0 GB` → `66.6 GB` → `20.2 GB`, `25.4×` reduction) is computed deterministically in `labs/lab06_llm_post_training_and_peft_adaptation.py`.

## Mathematical Derivations & Hardware Equations

1. **Full Updating vs. LoRA vs. QLoRA Memory Breakdown (Lecture 14):**
   - For a `P`-parameter model with AdamW in mixed precision:
     - **Full Weight Updating:** `2P` (16-bit weights) + `2P` (16-bit grads) + `4P` (32-bit master weights) + `8P` (32-bit Adam `m, v`) = **`16P` bytes** (`512.0 GB` for 32B).
     - **LoRA (`r << d`):** Frozen base `2P` + trainable fraction `f ≈ 0.5%` at `16 f P` = **`~2.08P` bytes** (`66.6 GB` for 32B).
     - **QLoRA (4-bit NF4 + double-packed scales):** Frozen base `~0.55P` + `16 f P` = **`~0.63P` bytes** (`20.2 GB` for 32B — fits comfortably on a single 48 GB GPU, `25.4×` smaller than full updating).
2. **Zero-Delay Adapter Merging:**
   - Forward pass: `h = W_0 x + (α / r) B (A x)`, where `A ∈ R^{r×d_in}` (random normal init) and `B ∈ R^{d_out×r}` (zero init so `ΔW = 0` at step 0).
   - Deployment merge: `W_merged = W_0 + (α / r) B A` — identical math operations and wait time to the base model.

## Source: `research/deep-surveys/long-context-attention-sinks-and-lserve.md`

# Pinning Opening Sink Words and Separating Retrieval Heads Shrinks Long-Context Memory Nearly Fourfold

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does evicting the very first four words of a chat break a sliding-window language model, and why do only a quarter of attention heads actually need the full 128k history?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-15.txt` (88 slides) — SHA-256 `df710c2fff02b3f3…`
- `analysis/lectures/lec-15.md` — SHA-256 `5db3aac3f61269b4…`
- `analysis/why-ladder/long-context-sparse-attention-lserve.json` — SHA-256 `c05ddee7d5215fc0…`

## Scope & Local Evidence

This survey synthesizes MIT 6.5940 Fall 2026 Lecture 15 (`raw-material/slides/text/lec-15.txt` and `analysis/lectures/lec-15.md`).

- **Lecture 15 (`raw-material/slides/text/lec-15.txt`):** Covers LongLoRA long-context adaptation, Needle-in-a-Haystack recall tests, StreamingLLM for infinite streaming chats, DuoAttention separating full-history retrieval heads from local streaming heads (with chunked prompt reading), and LServe hierarchical paging for unified long-context serving.

## First-Principles Causal Chain

1. Dense attention over 128k+ words forces every attention head to store and haul gigabytes of saved key-value notes for every generated word.
2. Naive sliding windows that drop the opening words fail abruptly because softmax normalization must sum to one and dumps unneeded probability mass onto those opening sink words.
3. Keeping the opening sink words plus a local sliding window for streaming heads (StreamingLLM and DuoAttention), while keeping full hierarchically paged history blocks only for retrieval heads (LServe), slashes saved-note memory and wire traffic while keeping long-range recall intact.

## Evidence Boundaries

Lecture 15 establishes LongLoRA, StreamingLLM, DuoAttention, and LServe. Saved-note memory and bandwidth savings across retrieval-head ratios (`16.0 GB` down to `4.09 GB`, `3.91×` reduction at `25%` retrieval heads) are simulated deterministically in `labs/lab07_long_context_attention_sinks_and_lserve.py`.

## Mathematical Derivations & Hardware Equations

1. **Saved-Note Scaling & Softmax Sinks (Lecture 15):**
   - Dense key-value footprint: `Bytes_KV = 2 * L_layers * H_kv * d_head * S_ctx * bpe`. For 32 layers, 8 grouped-query heads, `d = 128`, 16-bit floats at `S_ctx = 128k` (`131,072` words): **`16.0 GB` per single conversation**.
   - Softmax requires `Σ_j softmax(q_i · k_j / √d) = 1`. Even when a head needs no distant match from history, it must place probability mass somewhere—dumping it onto the first few visible words (**attention sinks**). Evicting those opening words redistributes huge scores across remaining keys and ruins output quality.
2. **DuoAttention & LServe Memory/Bandwidth Formula:**
   - Let `ρ` be the fraction of retrieval heads (keeping full `S_ctx`) and `1 - ρ` be streaming heads (keeping `S_sink + S_win`, e.g., `4 + 1020 = 1024`).
   - Effective saved-note length: `S_eff = ρ S_ctx + (1 - ρ)(S_sink + S_win)`.
   - At `ρ = 0.25, S_ctx = 131,072`: `S_eff = 33,536` → **`3.91×` saved-note memory and decode wire-traffic reduction** (`16.0 GB → 4.09 GB`) with intact needle-in-a-haystack recall.

## Source: `research/deep-surveys/production-serving-and-distributed-training-ii.md`

# Compressing Gradients, Overlapping WAN Stalls, and Separating Prompt From Reply Defeat Network and Memory Walls

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does cross-datacenter training stall on the speed of light even when gradients are compressed 512×, and why does separating prompt reading from word-by-word reply generation cut serving delay more than twofold?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-22.txt` (76 slides, `Lec20-Distributed-Training-II.pdf`, Dec 1, 2026) — Text SHA-256 `554169bc2e1927d5…`, PDF SHA-256 `f1abfc17cf00a63b…`
- `raw-material/slides/text/lec-19.txt` (103 slides, Distributed Training Part I) — SHA-256 `9354f731879f050f…`
- `raw-material/slides/text/lec-13.txt` (LLM Low-Bit Packing & Deployment) — SHA-256 `0b624a981a9bcd01…`
- `analysis/lectures/lec-22.md` — Lecture 22 milestone brief
- `raw-material/labs/labs-manifest.json` — Lab 5 (*LLM Deployment on Laptop*, live Google Drive folder `1ZA9ZpLFHnEXr8sJ-e4lkJyMGvtoQ55A0`)

## Scope & Honest Inspection Boundaries (Dec 2, 2026)

- **Fully Inspected (`complete_source_read`):** Lecture 19 (`raw-material/slides/text/lec-19.txt`, 103 slides) and Lecture 22 (`raw-material/slides/text/lec-22.txt`, 76 slides, posted live on `https://hanlab.mit.edu/courses/2026-fall-65940` as `Lec20-Distributed-Training-II.pdf` with video `W0acduQHHjY`), plus Lecture 13 (`raw-material/slides/text/lec-13.txt`) for deployment foundations.
- **Explicit TBA Boundary:** As of Dec 2, 2026, Lecture 20 (*Guest Lecture I*, Nov 19) and Lecture 21 (*Guest Lecture II: Efficient Inference in Production*, Nov 24) still have `#` placeholder links for both slides and videos on the official MIT 6.5940 Fall 2026 schedule. No guest-lecture slides or numbers are invented here; the Disaggregated Prefill–Decode goodput and laptop 4-bit decode equations below are derived from first-principles hardware roofline modeling aligned with Lecture 13 and Lab 5.

## Mathematical Derivations & Hardware Equations

### 1. Hybrid Parallelism & Automatic Graph Partitioning (Lecture 22, Slides 4–14)
- **2D / 3D / 2D-Sequence Parallelism:** Combine intra-node high-bandwidth weight splitting (or intra-node All-to-All sequence repartitioning in LongVILA) with inter-node Pipeline Parallelism, Data Parallelism (ZeRO/FSDP), and Ring Attention.
- **Alpa Hierarchical Cost Model:** Partition a compute graph into `S` pipeline stages via Dynamic Programming (inter-op pass) and assign SPMD sharding strategies per operator via 0-1 Integer Linear Programming (intra-op pass):
  $$\text{Cost}(\mathcal{G}) = \sum_{v \in \mathcal{G}} \left(T_{\text{comp}}(v, s_v) + T_{\text{comm}}(v, s_v)\right) + \sum_{(u,v) \in \mathcal{E}} T_{\text{reshard}}(s_u, s_v)$$

### 2. Gradient Compression: Overcoming the Network Bandwidth Bottleneck (Lecture 22, Slides 26–60)
- **Deep Gradient Compression (DGC) with Momentum Correction:** Naive top-$k$ gradient pruning diverges on ResNet-110 (CIFAR-10) because local gradient accumulation shifts the momentum trajectory. DGC accumulates *velocity* rather than raw gradients:
  $$u_t = m \cdot u_{t-1} + g_t, \qquad v_t = v_{t-1} + u_t, \qquad \tilde{g}_t = \text{TopK}(v_t, k), \qquad v_t \leftarrow v_t - \tilde{g}_t$$
  Combined with learning-rate and exponential sparsity warm-up plus local gradient clipping, DGC achieves **99.9% gradient sparsity** (277×–597× on ImageNet AlexNet/VGG, 462× on language modeling, 608× on speech recognition; short of 1000× due to index overhead and unpruned biases).
- **PowerSGD Low-Rank Gradient Compression:** Irregular sparse masks densify during Ring All-Reduce across $N$ workers. PowerSGD factorizes each gradient matrix $G \in \mathbb{R}^{n \times m}$ into dense rank-$r$ factors $P \in \mathbb{R}^{n \times r}$ and $Q \in \mathbb{R}^{m \times r}$ via one step of power iteration with error feedback:
  $$R_{\text{PowerSGD}} = \frac{n \cdot m}{r (n + m)}$$
  Because $P$ and $Q$ share identical shapes across all workers, PowerSGD uses native All-Reduce (constant $O(1)$ decode time in worker count $W$) rather than All-Gather ($O(W)$ decode time), cutting rank-4 traffic on $4096 \times 4096$ matrices by `512.0×`.
- **Gradient Rounding (1-Bit SGD / 1-Bit Adam & TernGrad):** Compressing 32-bit gradients to 1-bit sign plus column-wise scale (with error accumulation) yiel
