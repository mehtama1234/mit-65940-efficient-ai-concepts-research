# Why do high-resolution Vision Transformers choke on large images, and how do linear attention and next-scale generation fix them?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** grid, pair, order, coarse, fine, fast

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do linear attention and coarse-to-fine scale prediction make high-resolution vision models run in real time?

Large images split into thousands of patches, so checking every patch pair explodes memory and time. Switching the math order lets linear attention summarize the whole grid once instead of comparing every pair, keeping dense vision fast. Generating images from coarse layouts to fine details cuts hundreds of sequential steps down to about ten, unless tiny scattered details need exact pair checks.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Replacing quadratic softmax all-pairs attention with ReLU linear attention (`φ(Q)(φ(K)^T V)` in EfficientViT-SAM) and replacing raster next-token image generation with coarse-to-fine next-scale prediction (VAR / HART).
2. **Why it helps:** Associating `φ(K)^T V` first drops complexity from `O(N^2 d)` to `O(N d^2)` and removes hardware-slow softmax exponentials, while VAR predicts whole resolution scales in parallel in ~10 steps instead of 1,024 sequential token steps.
3. **Why that matters:** High-resolution images (`1024×1024+`) create thousands of visual patches whose quadratic attention tables and sequential pixel decoding overwhelm GPU memory bandwidth and latency.
4. **Simple picture:** Picture surveying a stadium of four thousand people: instead of asking every person to interview every other person, you tally sixty summary counts once, and sketch a painting from rough shapes to fine brush strokes instead of one pixel dot at a time.
5. **What would disprove it:** If ReLU linear attention fails to reduce latency over dense softmax attention at 1024×1024 resolution, or if VAR requires as many forward passes as raster next-token AR, then quadratic pair scaling and sequential steps were not the bottleneck.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Drawing a city map by sketching major highways first and filling street blocks in parallel, rather than drawing one millimeter square from top-left to bottom-right.
- **Where the analogy breaks:** A human artist freely erases mistakes across scales, whereas VAR commits each coarse discrete scale causally and HART relies on a lightweight residual diffusion head to recover fine continuous texture.
- **Boundary / counterexample:** When sequence length N is smaller than head dimension d (very tiny images), `O(N d^2)` linear attention offers no speedup over `O(N^2 d)` softmax attention.
- **Transfer puzzle:** A satellite-imagery team scales a ViT segmentation model from 256×256 to 2048×2048 tiles; latency explodes 40x and runs out of memory on softmax attention. *Predict why doubling resolution quadruples patch count and explodes softmax cost 16x, and name the architectural swap that keeps global receptive field linear in pixels.*
  - *Strong answer:* Shows that doubling H and W multiplies patch count N by 4 and quadratic softmax N^2 by 16; recommends ReLU linear attention with local depthwise mixing (EfficientViT) so global attention scales linearly O(N d^2).
  - *Common misconception:* Assumes shrinking the MLP hidden dimension fixes the N^2 attention memory explosion at 2048×2048.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **ReLU Linear Attention (EfficientViT-SAM)** (Changing multiplication order to summarize the grid once in O(N d^2) without softmax), **VAR (Visual Autoregressive Next-Scale Modeling)** (Generating images from coarse layouts to fine grids in ~10 parallel steps), **HART (Hybrid Autoregressive + Diffusion)** (Pairing fast coarse-to-fine discrete generation with a tiny continuous detail head)
- **Source:** `research/deep-surveys/efficient-vits-and-visual-autoregression.md` (SHA-256: `ea7c17d6c65de225…`)
- **What proof does not establish:** Lecture 16 covers EfficientViT-SAM, SparseViT, VAR, and HART; exact FID/mIoU trade-offs depend on backbone depth and tokenizer codebook size.
