# Linear ReLU Attention and Coarse-to-Fine Scale Prediction Remove Quadratic Costs in High-Resolution Vision

- **Domain:** `mit-65940-efficient-ai-concepts-research`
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
