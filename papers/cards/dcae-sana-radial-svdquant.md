# DC-AE, SANA, Sparse VideoGen, Radial Attention & SVDQuant (W4A4)

- **Year / Venue:** 2024-2025 · ICLR / ICML · MIT 6.5940 Lec 17-18
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `information`
- **Hardware Target:** Consumer RTX Laptops & Cloud GPUs
- **Linked MML Packet:** [`mml/efficient-vits-diffusion-and-distributed-training.json`](../../mml/efficient-vits-diffusion-and-distributed-training.json)
- **Linked Zero-GPU Lab:** `labs/lab08_efficient_vits_diffusion_and_distributed_training.py`
- **Feeds North-Star Product(s):** [`04-realtime-visual-video-engine`](../../vision/products/04-realtime-visual-video-engine.md), [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md)

## Core Mechanism

32×-64× spatial latent compression (DC-AE) + linear/radial video attention + 16-bit low-rank branch absorbing outliers for W4A4 diffusion quantization (SVDQuant).

## Verified / Structural Leverage

256× quadratic attention pair reduction on 1024px images (Lab 08); sub-second 4K generation on laptop GPUs.

## Honest Failure Mode & Boundary

Aggressive 64× compression can blur ultra-dense tiny text and subtle multi-second video geometry.
