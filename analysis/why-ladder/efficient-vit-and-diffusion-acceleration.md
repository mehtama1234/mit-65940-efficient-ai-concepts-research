# Linear-Attention ViTs & Diffusion Acceleration (DC-AE, SANA, Sparse VideoGen & W4A4)

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:efficient-vit-and-diffusion-acceleration`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-17.txt`
- **SHA-256:** `0516a414a805d2539532c5d60ff1ab7d414a1b619f84f0d4fa75c5103300b024`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Compressing visual tokens aggressively (DC-AE 32x-64x), replacing quadratic softmax attention with linear or radial/sparse attention (EfficientViT, SANA, Sparse VideoGen), and absorbing outliers into a low-rank branch for W4A4 quantization (SVDQuant).
2. **Why it helps:** Cutting spatial token count by 64x and replacing all-pairs softmax with linear or radial sparse patterns removes quadratic token-by-token scaling, while a small 16-bit low-rank branch absorbs extreme outliers so the main weights and activations quantize cleanly to 4 bits.
3. **Why that matters (`information` limit):** High-resolution images and long videos generate tens of thousands of tokens repeated across dozens of denoising steps, so dense quadratic attention and 16-bit weights overwhelm both compute and memory.
4. **Simple picture:** Picture sketching a movie storyboard by first shrinking each frame to its essential shorthand, only comparing nearby motion instead of every pixel in every frame, and keeping a tiny high-precision note for the few sharp edges.
5. **Disproof test:** If compressing latent space 32x in DC-AE or quantizing diffusion weights and activations to W4A4 with a low-rank branch visibly blurs fine text or structure compared to FP16, then too much spatial information was discarded.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `shrink`, `token`, `nearby`, `detail`, `branch`, `fast`
- **Question & purpose:** How can high-resolution image and video generators run in seconds on a laptop instead of minutes on a data-center GPU?
- **Plain answer:** High-resolution images and videos create huge grids of visual tokens that explode all-pairs work across every step. Deep compression shrinks the grid first, and sparse attention focuses on nearby visual context instead of every distant pixel. Adding a tiny clean branch holds sharp outlier detail so 4-bit math stays fast.
- **Answer-changing condition:** If an image requires ultra-dense pixel-exact global matching across tiny text everywhere, aggressive token compression or sparse windows can miss fine artifacts.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Streaming 4K video by encoding key shapes and motion vectors between nearby frames rather than sending every raw pixel independently every thirtieth of a second.
- **What the analogy does NOT preserve:** Video codecs compress an already-finished recording, whereas DC-AE, SANA, and Sparse VideoGen must preserve enough latent structure for a generative denoiser to synthesize new scenes from noise.
- **Unfamiliar transfer puzzle:** A 3D medical imaging model processes 512x512x64 scans using dense global self-attention and runs out of memory. Standard 4-bit quantization ruins edge contrast around tumors. What two visual-efficiency ideas apply directly here?
- **Same mechanism:** Both cases hit the information and movement limits: higher-compression autoencoders plus linear/radial sparse attention cut quadratic token cost, while low-rank outlier absorption (SVDQuant) preserves sharp contrast under 4-bit quantization.

### Transfer Rubric

- **Strong:** Recommends stronger spatial downsampling/compression (DC-AE style) paired with linear or locality-aware sparse attention (EfficientViT/Radial Attention) to tame token count, plus low-rank outlier absorption (SVDQuant) or progressive residual quantization to keep 4-bit edge fidelity.
- **Partial:** Suggests downsampling the scan or using windowed attention, without addressing how to preserve 4-bit outlier contrast.
- **Misconception:** Assumes reducing denoising steps alone solves the quadratic per-step memory explosion of 3D global attention.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Deep Compression Autoencoder (DC-AE) & SANA** | Shrinking image grids 32x-64x into compact tokens paired with linear attention for fast generation |
| **Sparse VideoGen & Radial Attention** | Skipping weak distant pixel pairs in video diffusion so attention focuses on nearby spatial-temporal motion |
| **SVDQuant (W4A4 + Low-Rank Branch) / Progressive Residual Quantization** | Absorbing extreme outliers in a tiny high-precision branch so the main 4-bit math preserves sharp detail |

### Evidence Boundaries

- **Boundaries:** Lectures 16-18 cover ViT, autoregressive visual generation, and image/video diffusion acceleration (EfficientViT, DC-AE, SANA, Sparse VideoGen, Radial Attention, W4A4 quantization).
- **Verification script:** `none`
- **Source spans:**
  - Lec16 Slides 11-102: EfficientViT-SAM, SparseViT, Locality-aware Parallel Decoding, VAR, HART
  - Lec17 Slides 29-71: Latent Diffusion, DC-AE, SANA, SANA-Video, LongLive 2.0
  - Lec18 Slides 9-65: Sparse VideoGen, Radial Attention, W4A4 Quantization & Outlier Smoothing
