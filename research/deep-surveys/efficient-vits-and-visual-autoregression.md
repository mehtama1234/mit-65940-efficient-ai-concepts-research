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
