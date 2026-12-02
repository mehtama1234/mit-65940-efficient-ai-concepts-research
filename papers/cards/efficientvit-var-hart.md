# EfficientViT-SAM, SparseViT, VAR & HART

- **Year / Venue:** 2023-2025 · ICCV / NeurIPS · MIT 6.5940 Lec 16
- **Theme:** `efficient_generative_ai_llms_vits_diffusion` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Edge & Cloud Vision GPUs
- **Linked MML Packet:** [`mml/efficient-vits-and-visual-autoregression.json`](../../mml/efficient-vits-and-visual-autoregression.json)
- **Linked Zero-GPU Lab:** `labs/lab10_efficient_vits_and_visual_autoregression.py`
- **Feeds North-Star Product(s):** [`04-realtime-visual-video-engine`](../../vision/products/04-realtime-visual-video-engine.md), [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Replaces O(N^2 d) softmax with O(N d^2) ReLU linear attention + local depthwise convs; VAR predicts coarse-to-fine scales in ~10 parallel steps; HART adds a residual diffusion detail head.

## Verified / Structural Leverage

64.01× fewer attention MACs at 1024px; 102.4× fewer sequential AR steps (Lab 10).

## Honest Failure Mode & Boundary

Linear attention offers no advantage when N < d (very small images); discrete VQ tokenizers lose fine detail without HART residual diffusion.
