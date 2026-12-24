---
source_id: "frontier:nvfp4-activations-flipquant-razer-2026"
title: "Native FP4 Activations vs. W4A16 Dequant Overhead, FlipQuant MIXFP4, and RaZeR (Nov-Dec 2026)"
authors: ["Mehmet Gokce", "Cheng-Shian Yeh", "Yuzong Chen"]
year: 2026
primary_sources:
  - "raw-material/uploaded/linkedin/2026-12-19-mehmet-g-k-e-044211961857.md"
  - "raw-material/uploaded/linkedin/2026-11-17-cheng-shian-yeh-130825678848.md"
  - "raw-material/uploaded/linkedin/2026-12-06-yuzong-chen-319517478912.md"
  - "https://arxiv.org/abs/2611.18769"
  - "https://github.com/MehmetGoekce/nemotron-nvfp4"
  - "https://github.com/brian030128/flipquant"
inspection_scope: "complete_source_read"
review_status: "draft_awaiting_meaning_review"
claims_allowed: false
---

# Native FP4 Activations vs. W4A16 Dequant Overhead, FlipQuant MIXFP4, and RaZeR (2026)

## 1. W4A16_NVFP4 vs. True W4A4 NVFP4 in Production Prefill (`[Practitioner Post]`)
- Measured by Mehmet Gokce (Dec 19, 2026) on identical 52-layer, 128-expert, 6-active-expert Nemotron 3 architectures on the same GPU and vLLM version:
  - **Nemotron 3.5 Lightning (`W4A16_NVFP4`):** Stores 4-bit weights but keeps activations in 16-bit, running through Marlin 16-bit math. Overall prefill ran **~15% slower than BF16**, and MoE experts took **106.9 ms** on an 8,192-token prefill (versus **78.1 ms** in BF16).
  - **Nemotron 3 Nano (`NVFP4` W4A4):** Quantizes both weights and activations to 4-bit so native FP4 tensor cores execute directly. MoE experts dropped to **26.5 ms** (nearly **3x faster** than BF16 experts and **1.5x–1.7x faster** overall prefill), with no significant quality difference on 500 GSM8K and 500 MMLU-Pro items.
- **Verification check:** Inspect `hf_quant_config.json` (`NVFP4` vs. `W4A16_NVFP4`) and benchmark prefill against BF16 before shipping.

## 2. FlipQuant: Gradient-Guided Hardware-Native MIXFP4 (`arXiv:2611.18769`)
- Selects between two 4-bit formats per Matrix Multiply-Accumulate (MMA) weight tile (16x64): `E2M1` (wider 12x dynamic range for outlier-heavy blocks) or `E0M3` (uniform grid for flat blocks), learned via end-to-end Kullback-Leibler (KL) distillation against a BF16 teacher.
- **Measured results `[Published Paper / Practitioner Post]`:** Closes **42.5%** of NVFP4's perplexity gap to BF16 on average across 6 language models and 2 corpora (versus 13.3% for FourOverSix), with **1.7%–1.9%** median GEMM overhead on Blackwell SM100 and SM120 GPUs.

## 3. RaZeR (NeurIPS 2026)
- Improves NVFP4 quantization accuracy with zero additional memory cost beyond standard NVFP4 storage.
