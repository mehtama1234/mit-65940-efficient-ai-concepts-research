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
- Network bandwidth can be scaled via hardware upgrades or compression, whereas physical propagation latency is bounded by the speed of light (e.g., 162 ms Shanghai–Boston, producing 3.5×–5.8× throughput drops in synchronous WAN training).
- **DGA Staleness-Corrected Update:** Overlap $D$ steps of local compute with gradient transmission so communication is hidden whenever $D \cdot T_{\text{comp}} \ge T_{\text{comm}}$:
  $$w^{(i, j)} = w^{(i, j)} - \eta \left(\nabla w^{(i, j)} - \nabla w^{(i - D, j)} + \overline{\nabla w}^{(i - D)}\right)$$
  On ResNet-18 (CIFAR-10) at delay $D = 20$, staleness correction recovers accuracy from 84.2% to 88.7%, achieving up to 7.1× (vision) and 7.5× (language) speedup on 8 geo-distributed nodes over synchronous baselines.

### 4. Production Serving: Disaggregated Prefill–Decode (PD) Goodput
- Colocating compute-bound Prefill (bound by Time-To-First-Token, TTFT) with memory-bandwidth-bound Decode (bound by Time-Per-Output-Token, TPOT) creates head-of-line interference:
  $$\text{TPOT}_{\text{colocated}} \approx \text{TPOT}_{\text{base}} + \lambda_{\text{prefill}} \cdot T_{\text{prefill}}$$
- Disaggregating Prefill ($N_P$ replicas) and Decode ($N_D$ replicas) with KV-cache transfer over high-speed interconnect isolates both SLAs. SLA-compliant cluster goodput is:
  $$G_{\text{PD}} = \min\!\left(N_P \cdot R_P(\text{TTFT}_{\max}),\; N_D \cdot R_D(\text{TPOT}_{\max})\right)$$
  subject to KV transfer time $T_{\text{KV}} = \frac{2 L_{\text{layers}} n_{\text{kv}} d_{\text{head}} L_{\text{in}} \cdot b_{\text{kv}}/8}{B_{\text{link}}} \ll \text{TTFT}_{\max}$.

### 5. On-Device Laptop LLM Deployment Memory Bandwidth (Lab 5 + Lecture 13)
- Single-user laptop LLM decode ($B = 1$) performs $\approx 2P$ FLOPs per token while streaming all $P$ model weights plus the KV cache from unified DRAM:
  $$\text{Tok/s}_{\text{roof}} = \frac{\text{BW}_{\text{mem}}}{P \cdot (b / 8) + \text{KV}_{\text{bytes}}(L)}$$
- Quantizing an 8B LLM from FP16 ($b = 16$, 16.0 GB weights) to INT4 ($b = 4$, 4.0 GB weights + ~0.25 GB group-scale overhead) on a 200 GB/s unified-memory laptop reduces bytes moved per token nearly 3.8×, lifting theoretical decode throughput from ~12 tok/s to ~45 tok/s while fitting comfortably inside 16 GB laptop RAM.

## Evidence Boundaries

All Lecture 22 numbers (277×–608× DGC compression, 162 ms latency floor, 84.2% → 88.7% DGA staleness correction, 7.1×/7.5× 8-node speedups) come directly from inspected `raw-material/slides/text/lec-22.txt`. Guest Lectures I & II (Lectures 20–21) remain TBA on the official course page as of Dec 2, 2026; Disaggregated PD goodput, gradient compression communication savings, and laptop 4-bit LLM decode tok/s are deterministically verified in `labs/lab12_production_serving_and_distributed_training_ii.py`.
