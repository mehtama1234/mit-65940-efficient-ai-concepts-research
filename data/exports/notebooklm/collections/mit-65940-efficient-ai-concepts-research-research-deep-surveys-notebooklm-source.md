# mit-65940-efficient-ai-concepts-research — Collection: research-deep-surveys

> Auto-compiled by Signal-Desk Backfill Engine (`2026-12-07`) | Files: 12

## Source: `research/deep-surveys/distributed-training-and-zero-fsdp.md`

# Wave 3 · Pillar 11: 3D Distributed Training (DP/TP/PP/SP), Collective Comm & ZeRO/FSDP

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `feedback_or_delay`
- **Status:** Evidence-pinned PhD-depth local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-19.txt` (103 slides) — SHA-256 `9354f731879f050f…`
- `analysis/lectures/lec-19.md` — SHA-256 `63a7ccf6c6743bec…`
- `analysis/why-ladder/distributed-parallelism-dp-tp-pp-zero.json` — SHA-256 `551788f7f4ea6958…`

## Scope & Local Evidence
Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 19 (`lec-19.txt`, 103 slides, and `analysis/lectures/lec-19.md`).
- Covers Data Parallelism (DP), Tensor Parallelism (TP), Pipeline Parallelism (PP), Sequence Parallelism (SP), Parameter Server vs. Ring and Recursive-Halving All-Reduce, and **ZeRO-1 / ZeRO-2 / ZeRO-3 / FSDP** memory-state sharding.

## Mathematical Derivations & Hardware Equations
1. **Collective Communication Complexity (`N` GPUs, message size `M`, link bandwidth `B`, latency `α`):**
   - **Parameter Server:** `T_PS = 2 N M / B` (bottlenecked at central server, scales linearly with `N`).
   - **Ring All-Reduce:** `T_ring = 2 (N - 1) α + 2 ((N - 1) / N) (M / B)` — bandwidth term stays constant (`< 2 M / B`) as `N → ∞`, ideal for large gradient tensors.
   - **Recursive-Halving / Doubling All-Reduce:** `T_rh = 2 log_2(N) α + 2 ((N - 1) / N) (M / B)` — logarithmic latency for small/medium tensors.
2. **ZeRO / FSDP Memory Sharding per GPU (`P` params, `N` GPUs):**
   - Standard DP (redundant copies): `16 P` bytes (`2P` weights + `2P` grads + `12P` FP32 master/Adam).
   - **ZeRO-1** (shard optimizer): `4P + 12P/N`.
   - **ZeRO-2** (shard optimizer + grads): `2P + 14P/N`.
   - **ZeRO-3 / FSDP** (shard optimizer + grads + weights): `16P/N` (linear `N×` memory reduction!).
3. **Pipeline Parallelism Bubble Fraction:**
   - For `p` pipeline stages and `m` microbatches: `F_bubble = (p - 1) / (m + p - 1)`. Keeping bubble `< 15%` requires `m >= 6 p`.

## Evidence Boundaries
Lecture 19 covers DP, TP, PP, SP, collective communication, and ZeRO/FSDP; Ring vs. Parameter-Server bandwidth scaling, ZeRO-1/2/3 memory per GPU, and pipeline bubble curves are verified in `labs/lab11_distributed_training_and_zero_fsdp.py`.

## Source: `research/deep-surveys/efficient-vits-and-visual-autoregression.md`

# Wave 3 · Pillar 10: Efficient Vision Transformers (EfficientViT-SAM, SparseViT) & VAR/HART

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned PhD-depth local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-16.txt` (109 slides) — SHA-256 `26100c235612fb1f…`
- `analysis/lectures/lec-16.md` — SHA-256 `ecdcc8bf4837ba86…`
- `analysis/why-ladder/efficient-vit-and-diffusion-acceleration.json` — SHA-256 `03ea66e1f07a414d…`

## Scope & Local Evidence
Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 16 (`lec-16.txt`, 109 slides, and `analysis/lectures/lec-16.md`).
- Covers high-resolution dense prediction bottlenecks, Window Attention, **EfficientViT-SAM** (ReLU linear attention accelerating Segment Anything without accuracy loss), **SparseViT**, locality-aware parallel decoding, **VAR** (next-scale Visual Autoregression), and **HART** (Hybrid Autoregressive + Diffusion visual generation).

## Mathematical Derivations & Hardware Equations
1. **Softmax Attention vs. ReLU Linear Attention (EfficientViT):**
   - Standard softmax attention: `O_i = (Σ_j exp(Q_i K_j^T / √d) V_j) / (Σ_j exp(Q_i K_j^T / √d))` — requires `O(N^2 d)` time and memory (`N = H W / p^2`).
   - ReLU Linear Attention replaces `exp(q·k)` with `φ(q) φ(k)^T` (`φ = ReLU`):
     `O = φ(Q) (φ(K)^T V) / (φ(Q) Σ_j φ(K_j)^T)`.
   - Computing `φ(K)^T V ∈ R^{d×d}` first changes complexity from `O(N^2 d)` to `O(N d^2)` — at `1024×1024` (`p=16`, `N=4096`, `d=64`), compute drops **`64×`** while removing hardware-unfriendly softmax exponentials!
2. **Next-Scale Visual Autoregression (VAR) & HART:**
   - Raster-scan next-token image AR requires `O(N)` sequential steps (`1,024` steps for `32×32` tokens).
   - VAR predicts coarse-to-fine resolution scales (`1×1 → 2×2 → ... → 32×32`) in only `~10` parallel steps, while **HART** adds a lightweight residual diffusion head to recover fine continuous detail lost by discrete VQ tokenizers.

## Evidence Boundaries
Lecture 16 covers EfficientViT-SAM, SparseViT, VAR, and HART; quadratic-to-linear attention FLOPs scaling across image resolutions and VAR step reduction are verified in `labs/lab10_efficient_vits_and_visual_autoregression.py`.

## Source: `research/deep-surveys/efficient-vits-diffusion-and-distributed-training.md`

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

## Source: `research/deep-surveys/hardware-aware-nas-and-tinyml-sram.md`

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

## Source: `research/deep-surveys/knowledge-distillation-and-netaug.md`

# Wave 3 · Pillar 9: Knowledge Distillation, Self-Distillation & NetAug Capacity Transfer

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `sample_support`
- **Status:** Evidence-pinned PhD-depth local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-09.txt` (84 slides) — SHA-256 `0d3e731c48702e05…`
- `analysis/lectures/lec-09.md` — SHA-256 `dcc83996a93da3c6…`
- `analysis/why-ladder/knowledge-distillation-capacity-transfer.json` — SHA-256 `26452224fcd5d565…`

## Scope & Local Evidence
Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 9 (`lec-09.txt`, 84 slides, and `analysis/lectures/lec-09.md`).
- Covers logit-based and feature-based Knowledge Distillation, Born-Again self-distillation, distillation for object detection, semantic segmentation, and LLM/VLM compression, plus **NetAug** (network augmentation for tiny models).

## Mathematical Derivations & Hardware Equations
1. **Temperature-Scaled Soft Targets (Dark Knowledge):**
   - Softened probability at temperature `T > 1`: `p_i(T) = exp(z_i / T) / Σ_j exp(z_j / T)`.
   - Combined distillation objective:
     `L = (1 - λ) CE(y, p_S(1)) + λ T^2 KL(p_T(T) || p_S(T))`.
   - The `T^2` factor restores gradient magnitude because `∂p_i(T)/∂z_i` scales as `1/T`.
   - In the high-`T` limit (`T >> |z|`), KL distillation reduces to matching zero-mean logits `||z_T - z_S||_2^2`, exposing rich inter-class similarity ratios erased by one-hot labels.
2. **NetAug (Reverse Dropout for Tiny Models):**
   - Tiny models suffer from *underfitting* rather than overfitting; traditional data augmentation or dropout hurts them.
   - NetAug embeds the tiny target model inside wider auxiliary supernetworks during training (`L_total = L_tiny + α L_aug_wide`), transferring extra gradient capacity without adding a single FLOP or byte at test time.

## Evidence Boundaries
Lecture 9 establishes logit/feature distillation across vision and LLMs plus NetAug; temperature-scaled soft-target entropy gain and NetAug zero-test-overhead capacity boost are verified in `labs/lab09_knowledge_distillation_and_netaug.py`.

## Source: `research/deep-surveys/llm-outlier-quantization-and-kv-paging.md`

# Wave 2 · Pillar 5: LLM Activation Outliers (SmoothQuant/AWQ) & Paged KV-Cache Serving

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-12.txt` (87 slides) — SHA-256 `fc4b4b9c19d518e4…`
- `raw-material/slides/text/lec-13.txt` (83 slides) — SHA-256 `0b624a981a9bcd01…`
- `analysis/lectures/lec-12.md` — SHA-256 `257554e2b70082a7…`
- `analysis/lectures/lec-13.md` — SHA-256 `8138a041f43dfd8b…`
- `analysis/why-ladder/llm-outlier-quantization-awq-smoothquant.json` — SHA-256 `54ab899867daa467…`
- `analysis/why-ladder/paged-kv-cache-and-serving-memory.json` — SHA-256 `ef9bf9292b18dfca…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 12 and 13 (and Labs 4-5: Quantization & Laptop LLM Deployment).
- **Lecture 12 (`lec-12.txt`):** Covers Transformer tokenization, causal masking, decoder-only prefill vs. decode regimes, KV-cache growth, Multi-Query Attention (MQA), and multimodal LLMs.
- **Lecture 13 (`lec-13.txt`):** Diagnoses systematic LLM activation outliers, derives SmoothQuant per-channel migration, Activation-Aware Weight Quantization (AWQ), QServe (W4A8KV4), PagedAttention block tables, parallel-sampling prefix sharing, and continuous batching.

## First-Principles Causal Chain
1. Autoregressive LLM decoding is strictly memory-bandwidth and HBM-capacity bound because every new token reads all weights plus the growing KV cache.
2. Naive 4-bit/8-bit quantization fails on LLMs because ~1% of activation channels carry 50x-100x spikes; SmoothQuant migrates scale onto matching weights while AWQ scales up activation-salient weight channels before rounding.
3. Contiguous max-length KV reservations waste >60% of HBM on unused future slots; PagedAttention splits KV history into small non-contiguous blocks with copy-on-write prefix sharing to multiply concurrent serving capacity.

## Evidence Boundaries
Lectures 12-13 establish SmoothQuant, AWQ, QServe, and PagedAttention; both SmoothQuant outlier MSE reduction and PagedAttention fragmentation collapse are verified in `labs/lab05_llm_outlier_quantization_and_kv_paging.py`.
## Mathematical Derivations & Hardware Equations
1. **SmoothQuant Equivalent Scale Migration (Lec 13):**
   - For `Y = X W`, apply diagonal per-channel migration `s ∈ R^{C_in}`:
     `Y = (X diag(s)^(-1)) (diag(s) W) = X_hat W_hat`.
   - Optimal channel scale: `s_j = max(|X_j|)^α / max(|W_j|)^(1 - α)` (typically `α = 0.5`), folding `diag(s)^(-1)` into the preceding LayerNorm/RMSNorm for zero runtime overhead.
2. **AWQ Salient Weight Protection:**
   - Quantizing weight `w` scaled by `s > 1` gives `Q(w s) / s * x`: rounding error shrinks by `1 / s` whenever `s > 1` does not overflow the group's max.
   - AWQ searches `s = s_X^α` (`α ∈ [0, 1]`) guided strictly by input activation magnitude `s_X = mean(|X|, dim=token)`, protecting the `~1%` salient channels without mixed-precision hardware stalls.
3. **PagedAttention Block Table & Fragmentation Math:**
   - Contiguous reservation wastes `W_contig = 1 - mean(L_i) / L_max` (for `L_i ~ U[64, 1400], L_max = 2048`: `~64.6%` wasted!).
   - PagedAttention with block size `B = 16` wastes at most `(B - 1) / 2 ≈ 7.5` tokens per sequence (`~1.1%` waste), yielding `~2.8×` higher concurrent batch capacity plus copy-on-write prefix sharing across parallel samples.

## Source: `research/deep-surveys/llm-post-training-and-peft-adaptation.md`

# Wave 2 · Pillar 6: Memory-Efficient LLM Post-Training, LoRA/QLoRA & Multimodal Alignment

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `sample_support`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-14.txt` (88 slides) — SHA-256 `95811b0141e99d64…`
- `analysis/lectures/lec-14.md` — SHA-256 `c435b925c9d066a0…`
- `analysis/why-ladder/efficient-llm-post-training-peft.json` — SHA-256 `fb4b93400827c360…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lecture 14 (`lec-14.txt` and `analysis/lectures/lec-14.md`).
- **Lecture 14 (`lec-14.txt`):** Covers RLHF, RL workflows for reasoning LLMs, parameter-efficient fine-tuning (BitFit, LoRA, QLoRA), Visual Language Models (VILA, VILA for Science, VILA-U), and prompt engineering for LLMs and diffusion models.

## First-Principles Causal Chain
1. Full fine-tuning stores FP32 master weights, gradients, and two Adam optimizer moments (~16 bytes/parameter), overflowing single-GPU memory and risking overfitting on small domain datasets.
2. Freezing base weights (in 4-bit NormalFloat under QLoRA) and optimizing thin low-rank adapter matrices (`Delta W = A B`) slashes optimizer/gradient memory by 10x-100x.
3. After adaptation, `A B` folds directly into the frozen weights for zero extra inference latency, while enabling multi-tenant adapter sharing and efficient RL/multimodal post-training.

## Evidence Boundaries
Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA; full fine-tuning vs. LoRA/QLoRA training memory and trainable-parameter ratios are computed deterministically in `labs/lab06_llm_post_training_and_peft_adaptation.py`.
## Mathematical Derivations & Hardware Equations
1. **Full Fine-Tuning vs. LoRA vs. QLoRA Memory Breakdown (Lec 14):**
   - For a `P`-parameter model with AdamW in mixed precision:
     - **Full FT:** `2P` (FP16 weights) + `2P` (FP16 grads) + `4P` (FP32 master weights) + `8P` (FP32 Adam `m, v`) = **`16P` bytes** (`512 GB` for 32B!).
     - **LoRA (`r << d`):** Frozen base `2P` + trainable fraction `f ≈ 0.5%` at `16 f P` = **`~2.08P` bytes** (`~66.6 GB` for 32B).
     - **QLoRA (4-bit NF4 + double quantization):** Frozen base `~0.55P` + `16 f P` = **`~0.63P` bytes** (`~20.2 GB` for 32B — fits on a single 48 GB GPU!).
2. **Zero-Latency Adapter Merging:**
   - Forward pass: `h = W_0 x + (α / r) B (A x)`, where `A ∈ R^{r×d_in}` (Gaussian init) and `B ∈ R^{d_out×r}` (zero init so `ΔW = 0` at step 0).
   - Deployment merge: `W_merged = W_0 + (α / r) B A` — identical FLOPs and latency to the base model.

## Source: `research/deep-surveys/long-context-attention-sinks-and-lserve.md`

# Wave 2 · Pillar 7: Long-Context Attention Sinks (StreamingLLM), DuoAttention & LServe

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-15.txt` (88 slides) — SHA-256 `df710c2fff02b3f3…`
- `analysis/lectures/lec-15.md` — SHA-256 `5db3aac3f61269b4…`
- `analysis/why-ladder/long-context-sparse-attention-lserve.json` — SHA-256 `c05ddee7d5215fc0…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lecture 15 (`lec-15.txt` and `analysis/lectures/lec-15.md`).
- **Lecture 15 (`lec-15.txt`):** Covers LongLoRA long-context fine-tuning, Needle-in-a-Haystack evaluation, StreamingLLM for infinite streaming applications, DuoAttention separating retrieval heads from streaming heads (with chunked prefilling), and LServe hierarchical paging for unified long-context serving.

## First-Principles Causal Chain
1. Dense attention over 100k+ tokens forces every attention head to store and haul gigabytes of KV cache per generated token.
2. Naive sliding windows that evict the very first tokens fail catastrophically because softmax normalization dumps excess probability mass onto opening attention-sink tokens.
3. Keeping initial sink tokens plus a local sliding window for streaming heads (StreamingLLM/DuoAttention), while preserving full hierarchically paged KV blocks only for retrieval heads (LServe), slashes KV memory and attention traffic while retaining long-range recall.

## Evidence Boundaries
Lecture 15 establishes LongLoRA, StreamingLLM, DuoAttention, and LServe; KV-cache memory and bandwidth savings across retrieval-head ratios are simulated deterministically in `labs/lab07_long_context_attention_sinks_and_lserve.py`.
## Mathematical Derivations & Hardware Equations
1. **KV-Cache Scaling & Softmax Attention Sinks (Lec 15):**
   - Dense KV footprint: `Bytes_KV = 2 * L_layers * H_kv * d_head * S_ctx * bpe`. For 32 layers, 8 GQA KV heads, `d = 128`, FP16 at `S_ctx = 128k`: **`16.0 GB` per single sequence**.
   - Softmax requires `Σ_j softmax(q_i · k_j / √d) = 1`. Even when a head needs no semantic retrieval from history, it must assign probability mass somewhere—dumping it onto the first few visible tokens (**attention sinks**). Evicting those tokens redistributes huge logits across remaining keys and collapses perplexity.
2. **DuoAttention & LServe Memory/Bandwidth Formula:**
   - Let `ρ` be the fraction of retrieval heads (keeping full `S_ctx`) and `1 - ρ` be streaming heads (keeping `S_sink + S_win`, e.g., `4 + 1020 = 1024`).
   - Effective KV length: `S_eff = ρ S_ctx + (1 - ρ)(S_sink + S_win)`.
   - At `ρ = 0.25, S_ctx = 128k`: `S_eff = 33,536` → **`3.91×` KV memory and decode bandwidth reduction** (`16.0 GB → 4.09 GB`) with intact needle-in-a-haystack recall.

## Source: `research/deep-surveys/production-serving-and-distributed-training-ii.md`

# Wave 4 · Pillar 12: Production Serving, Gradient Compression & Distributed Training (Part II)

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `waiting_or_movement`
- **Status:** Evidence-pinned PhD-depth local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-22.txt` (76 slides, `Lec20-Distributed-Training-II.pdf`, Dec 1, 2026) — Text SHA-256 `554169bc2e1927d5…`, PDF SHA-256 `f1abfc17cf00a63b…`
- `raw-material/slides/text/lec-19.txt` (103 slides, Distributed Training Part I) — SHA-256 `9354f731879f050f…`
- `raw-material/slides/text/lec-13.txt` (LLM Quantization & Deployment) — SHA-256 `0b624a981a9bcd01…`
- `analysis/lectures/lec-22.md` — Lecture 22 milestone brief
- `raw-material/labs/labs-manifest.json` — Lab 5 (*LLM Deployment on Laptop*, live Google Drive folder `1ZA9ZpLFHnEXr8sJ-e4lkJyMGvtoQ55A0`)

## Scope & Honest Inspection Boundaries (Dec 2, 2026)

- **Fully Inspected (`complete_source_read`):** Lecture 19 (`lec-19.txt`, 103 slides) and Lecture 22 (`lec-22.txt`, 76 slides, posted live on `https://hanlab.mit.edu/courses/2026-fall-65940` as `Lec20-Distributed-Training-II.pdf` with video `W0acduQHHjY`), plus Lecture 13 (`lec-13.txt`) for LLM deployment quantization foundations.
- **Explicit TBA Boundary:** As of Dec 2, 2026, Lecture 20 (*Guest Lecture I*, Nov 19) and Lecture 21 (*Guest Lecture II: Efficient Inference in Production*, Nov 24) still have `#` placeholder links for both slides and videos on the official MIT 6.5940 Fall 2026 schedule. No guest-lecture slides or numbers are invented here; the Disaggregated Prefill–Decode goodput and laptop 4-bit LLM decode equations below are derived from first-principles hardware roofline modeling aligned with Lecture 13 and Lab 5.

## Mathematical Derivations & Hardware Equations

### 1. Hybrid Parallelism & Automatic Graph Partitioning (Lecture 22, Slides 4–14)
- **2D / 3D / 2D-Sequence Parallelism:** Combine intra-node high-bandwidth Tensor Parallelism (or intra-node All-to-All sequence repartitioning in LongVILA) with inter-node Pipeline Parallelism, Data Parallelism (ZeRO/FSDP), and Ring Attention.
- **Alpa Hierarchical Cost Model:** Partition a computational graph into `S` pipeline stages via Dynamic Programming (inter-op pass) and assign SPMD sharding strategies per operator via 0-1 Integer Linear Programming (intra-op pass):
  $$\text{Cost}(\mathcal{G}) = \sum_{v \in \mathcal{G}} \left(T_{\text{comp}}(v, s_v) + T_{\text{comm}}(v, s_v)\right) + \sum_{(u,v) \in \mathcal{E}} T_{\text{reshard}}(s_u, s_v)$$

### 2. Gradient Compression: Overcoming the Network Bandwidth Bottleneck (Lecture 22, Slides 26–60)
- **Deep Gradient Compression (DGC) with Momentum Correction:** Naive top-$k$ gradient pruning diverges on ResNet-110 (CIFAR-10) because local gradient accumulation shifts the momentum trajectory. DGC accumulates *velocity* rather than raw gradients:
  $$u_t = m \cdot u_{t-1} + g_t, \qquad v_t = v_{t-1} + u_t, \qquad \tilde{g}_t = \text{TopK}(v_t, k), \qquad v_t \leftarrow v_t - \tilde{g}_t$$
  Combined with learning-rate and exponential sparsity warm-up plus local gradient clipping, DGC achieves **99.9% gradient sparsity** (277×–597× on ImageNet AlexNet/VGG, 462× on language modeling, 608× on speech recognition; short of 1000× due to index overhead and unpruned biases).
- **PowerSGD Low-Rank Gradient Compression:** Irregular sparse masks densify during Ring All-Reduce across $N$ workers. PowerSGD factorizes each gradient matrix $G \in \mathbb{R}^{n \times m}$ into dense rank-$r$ factors $P \in \mathbb{R}^{n \times r}$ and $Q \in \mathbb{R}^{m \times r}$ via one step of power iteration with error feedback:
  $$R_{\text{PowerSGD}} = \frac{n \cdot m}{r (n + m)}$$
  Because $P$ and $Q$ share identical shapes across all workers, PowerSGD uses native All-Reduce (constant $O(1)$ decode time in worker count $W$) rather than All-Gather ($O(W)$ decode time).
- **Gradient Quantization (1-Bit SGD / 1-Bit Adam & TernGrad):** Compressing FP32 gradients (32 bits) to 1-bit sign + column-wise scale (with error accumulation) yields up to **32×** payload reduction (minus scale overhead); unbiased stochastic TernGrad ($\mathbb{E}[Q(g_i)] = g_i$ on $\{-1, 0, +1\}$) yields **16×** reduction without error-feedback memory.

### 3. Speed-of-Light Latency & Delayed Gradient Averaging (DGA) (Lecture 22, Slides 19–22, 62–74)
- Network bandwidth can be sca

## Source: `research/deep-surveys/pruning-and-hardware-sparsity.md`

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

## Source: `research/deep-surveys/quantization-granularity-and-qat.md`

# Wave 1 · Pillar 3: Linear Quantization Granularity, Dynamic Range Calibration & QAT

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `information`
- **Status:** Evidence-pinned local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-05.txt` (70 slides) — SHA-256 `266a993a6091b8ee…`
- `raw-material/slides/text/lec-06.txt` (80 slides) — SHA-256 `f12a86891a407431…`
- `analysis/lectures/lec-05.md` — SHA-256 `b189458d0088102d…`
- `analysis/lectures/lec-06.md` — SHA-256 `1c52fe79a99affec…`
- `analysis/why-ladder/linear-quantization-granularity-qat.json` — SHA-256 `7c2f4f05eb3e8c6d…`

## Scope & Local Evidence
This pillar synthesizes MIT 6.5940 Fall 2026 Lectures 5 and 6 (and Lab 4: Quantization).
- **Lecture 5 (`lec-05.txt`):** Introduces floating-point vs. integer representations, K-Means weight quantization (Deep Compression), affine linear quantization `r = S(q - Z)`, and integer-only quantized matrix multiplication and fully-connected layers.
- **Lecture 6 (`lec-06.txt`):** Extends integer arithmetic to convolution, compares Post-Training Quantization (PTQ) granularities (per-tensor, per-channel, per-group), dynamic range calibration (Min-Max, KL divergence/entropy, MSE), Quantization-Aware Training (QAT with Straight-Through Estimator), Binary/Ternary networks (BNN, TTQ), and mixed-precision search (HAQ).

## First-Principles Causal Chain
1. Reducing bit-width from 32 bits to 8 or 4 bits exponentially shrinks the count of discrete representable levels (`2^b`).
2. Under per-tensor scaling, a single large outlier stretches the step size `S` across all channels, crushing normal values to zero and destroying signal information.
3. Tighter granularity (per-channel or per-group scales), MSE/KL clipping calibration, and QAT fake-quantization align discrete levels to the real data distribution while keeping integer MACs fast.

## Evidence Boundaries
Lectures 5 and 6 derive integer-only linear operators, PTQ/QAT, and HAQ mixed precision; per-tensor vs. per-group quantization MSE under outliers is reproduced deterministically in `labs/lab03_quantization_granularity_and_qat.py`.
## Mathematical Derivations & Hardware Equations
1. **Affine Linear Quantization (Lec 5):**
   - Mapping: `r = S (q - Z)`, where `S = (r_max - r_min) / (q_max - q_min)` and `Z = round(q_min - r_min / S)`.
   - **Integer-Only Matrix Multiplication (`Y = X W + b`):**
     ```text
     q_Y = Z_Y + (S_X S_W / S_Y) * [ Σ_k (q_X - Z_X)(q_W - Z_W) + q_b ]
     ```
     Because `M = S_X S_W / S_Y ∈ (0, 1)` is fixed offline, hardware approximates `M ≈ 2^(-n) M_0` with an integer multiply + arithmetic right-shift (`>> n`) — zero floating-point ops at runtime.
2. **Dynamic Range Calibration (Lec 6):**
   - **Min-Max:** Zero clipping error, maximal rounding noise under outliers (`Δ = (r_max - r_min) / (2^b - 1)`).
   - **MSE / KL (Entropy) Calibration:** Search clipping threshold `α < r_max` minimizing `E[(x - Q_α(x))^2]` or `D_KL(P || Q_α)` to trade rare tail clipping for dense core resolution.
3. **Quantization-Aware Training & Straight-Through Estimator (STE):**
   - Forward: `w_q = S * (clamp(round(w / S) + Z, q_min, q_max) - Z)`.
   - Backward (STE): `∂w_q / ∂w = 1` inside `[r_min, r_max]` and `0` outside, letting SGD update FP32 shadow weights around discrete rounding noise.
