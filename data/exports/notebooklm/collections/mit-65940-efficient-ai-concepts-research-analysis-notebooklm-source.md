# mit-65940-efficient-ai-concepts-research — Collection: analysis

> Auto-compiled by Signal-Desk Backfill Engine (`2026-12-28`) | Files: 38

## Source: `analysis/lectures/lec-01.md`

# Lecture 01: Introduction: Frontier AI, Efficient by Design

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_roofline_and_io_aware_execution`
- **Linked Why-Ladder Packets:** [`roofline-arithmetic-intensity-wall`](../why-ladder/roofline-arithmetic-intensity-wall.md)
- **Official Video:** https://www.youtube.com/watch?v=tY75czj43_4
- **Pinned Slide Text:** `raw-material/slides/text/lec-01.txt` (91 slides, SHA-256 `8d3bc58a2bb78d2e…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Why efficient AI computing matters across both cloud data centers and edge platforms (MCUs, Jetson Orin/Thor, laptops), spanning image/video/code generation, TinyChat, VLMs, and the three pillars of deep learning efficiency.

## Inspected Slide Milestones

- Song Han
- Deep Learning for Image Classification
- Efficient Image Recognition on Phones
- Promptable Image Segmentation
- Efficient Image Generation
- Efficient 3D Perception
- Efficient Neural Machine Translation
- : a lightweight LLM inference engine
- Vision-Language Models
- Vision-Language-Action Models
- Architectural support for quantization/pruning
- Current Landscape of Deep Learning

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-02.md`

# Lecture 02: Basics of Neural Networks & Efficiency Metrics

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_roofline_and_io_aware_execution`
- **Linked Why-Ladder Packets:** [`roofline-arithmetic-intensity-wall`](../why-ladder/roofline-arithmetic-intensity-wall.md), [`gpu-profiling-cuda-graphs-flashattention`](../why-ladder/gpu-profiling-cuda-graphs-flashattention.md)
- **Official Video:** https://www.youtube.com/watch?v=CzGTQseaM38
- **Pinned Slide Text:** `raw-material/slides/text/lec-02.txt` (86 slides, SHA-256 `d29a07d9ecf7f781…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Core layer primitives (convolution, pooling, ResNet-50) and why #Parameters and MACs alone fail to predict wall-clock latency: latency vs. throughput, arithmetic intensity, memory-bandwidth walls, and Lab 0/1 foundations.

## Inspected Slide Milestones

- Basics of Neural Networks
- Efficient Deep Learning Techniques are Essential
- Deep Neural Network
- Convolution Layer
- Strided Convolution Layer
- Pooling Layer
- Transformer
- VGG-16
- Efficiency Metrics
- Throughput
- Number of Parameters (#Parameters)
- Number of Activations (#Activations)

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-03.md`

# Lecture 03: Pruning and Sparsity (Part I)

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`structured-nm-pruning-sparse-hardware`](../why-ladder/structured-nm-pruning-sparse-hardware.md)
- **Official Video:** https://www.youtube.com/watch?v=IlPSXPrchrM
- **Pinned Slide Text:** `raw-material/slides/text/lec-03.txt` (71 slides, SHA-256 `d4703d158d7764ca…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Pruning granularities (fine-grained, pattern, vector, kernel, channel) and synapse-importance criteria (magnitude, scaling-based, second-order OBD/OBS, percentage-of-zero, regression-based).

## Inspected Slide Milestones

- Pruning and Sparsity
- Part 1 of This Course: Efficient Inference
- Memory is Expensive
- Neural Network Pruning
- Pruning Happens in Human Brain
- Pruning in the Industry
- Section 2: Pruning Granularity
- Pruning at Different Granularities
- Section 3: Pruning Criterion
- Selection of Synapses to Prune
- Magnitude-based Pruning
- Scaling-based Pruning

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-04.md`

# Lecture 04: Pruning and Sparsity (Part II): Ratios & Sparse Hardware

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`structured-nm-pruning-sparse-hardware`](../why-ladder/structured-nm-pruning-sparse-hardware.md)
- **Official Video:** https://www.youtube.com/watch?v=y-WU7PVj0cg
- **Pinned Slide Text:** `raw-material/slides/text/lec-04.txt` (119 slides, SHA-256 `7c332be00382da41…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Finding per-layer pruning ratios (sensitivity analysis, AMC, NetAdapt), iterative pruning and fine-tuning, and hardware/system support for sparsity (EIE, CSC/CSR, 2:4 sparse MMA, weight-stationary dataflow, TorchSparse).

## Inspected Slide Milestones

- Pruning and Sparsity
- Selection of Neurons to Prune
- Automatic Pruning
- Finetuning Pruned Neural Networks
- System & Hardware Support for Sparsity
- Dataflow
- PE PE PE PE
- Top-5 most cited papers in 50 years of ISCA
- System Support for M:N Sparsity
- Weight-stationary computation, separate matmul for diﬀerent weights
- Computation with grouping: balancing overhead and regularity
- TorchSparse++: Overlapped memory and computation

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-05.md`

# Lecture 05: Quantization (Part I): Number Formats & Linear Arithmetic

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`linear-quantization-granularity-qat`](../why-ladder/linear-quantization-granularity-qat.md)
- **Official Video:** https://www.youtube.com/watch?v=Qg_3N8pdK9s
- **Pinned Slide Text:** `raw-material/slides/text/lec-05.txt` (70 slides, SHA-256 `266a993a6091b8ee…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Floating-point vs. integer formats, K-Means weight quantization (Deep Compression), affine linear quantization r = S(q - Z), and integer-only quantized matrix multiplication and fully-connected layers.

## Inspected Slide Milestones

- Quantization
- Low Bit Operations are Cheaper
- Integer
- Floating-Point Number
- What is Quantization?
- Neural Network Quantization
- Before Quantization: Continuous Weight
- After Quantization: Discrete Weight after Retraining
- Huffman Coding
- Deep Compression Results
- Deep Compression on SqueezeNet
- What is Linear Quantization?

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-06.md`

# Lecture 06: Quantization (Part II): Granularity, PTQ, QAT & Mixed Precision

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`linear-quantization-granularity-qat`](../why-ladder/linear-quantization-granularity-qat.md)
- **Official Video:** https://www.youtube.com/watch?v=lPKZZyQxQXY
- **Pinned Slide Text:** `raw-material/slides/text/lec-06.txt` (80 slides, SHA-256 `f12a86891a407431…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Quantized convolution, Post-Training Quantization (PTQ), per-tensor/channel/group granularity, dynamic-range calibration (Min-Max, KL/entropy, MSE), Quantization-Aware Training (QAT & STE), Binary/Ternary (BNN/TTQ), and HAQ mixed precision.

## Inspected Slide Milestones

- Quantization
- K-Means-based Weight Quantization
- Linear Quantized Convolution Layer
- Symmetric Linear Quantization on Weights
- VS-Quant: Per-vector Scaled Quantization
- Dynamic Range for Quantization
- Quantization-Aware Training
- Binary/Ternary Quantization
- Binarization
- Accuracy Degradation of Binarization
- Mixed-Precision Quantization
- Solution: Design Automation

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-07.md`

# Lecture 07: Neural Architecture Search (Part I): Primitives & Search Spaces

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml`
- **Linked Why-Ladder Packets:** [`once-for-all-supernet-decoupled-nas`](../why-ladder/once-for-all-supernet-decoupled-nas.md), [`edge-hardware-co-design-naas`](../why-ladder/edge-hardware-co-design-naas.md)
- **Official Video:** https://www.youtube.com/watch?v=47nNIPj3B98
- **Pinned Slide Text:** `raw-material/slides/text/lec-07.txt` (75 slides, SHA-256 `b8298723ad49c04d…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Efficiency-accuracy frontiers, primitive ops (group conv, depthwise separable conv, inverted bottleneck), classic mobile blocks, and transitioning from manual design to automated NAS search spaces and search strategies.

## Inspected Slide Milestones

- Neural Architecture Search
- Trade-off Between Efficiency and Accuracy
- Recap: Primitive Operations
- Classic Building Blocks
- •Depthwise convolution is an extreme case of group convolution where the group number equals
- •Depthwise convolution has a much lower capacity compared to normal convolution.
- From Manual Design to Automatic Design
- Manually-Designed Neural Networks
- Illustration of NAS
- •Search space is a set of candidate neural network architectures.
- Search Space
- Input

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-08.md`

# Lecture 08: Neural Architecture Search (Part II): Once-for-All & NAAS

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml`
- **Linked Why-Ladder Packets:** [`once-for-all-supernet-decoupled-nas`](../why-ladder/once-for-all-supernet-decoupled-nas.md), [`edge-hardware-co-design-naas`](../why-ladder/edge-hardware-co-design-naas.md)
- **Official Video:** https://www.youtube.com/watch?v=vQ6YFJ2FlM4
- **Pinned Slide Text:** `raw-material/slides/text/lec-08.txt` (108 slides, SHA-256 `e55c56572dad54e1…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Fast accuracy estimation via weight-sharing supernets, decoupling training from hardware search with Once-for-All (OFA) progressive shrinking across diverse devices, and joint model-accelerator search (NAAS).

## Inspected Slide Milestones

- Neural Architecture Search
- Accuracy Estimation Strategy
- ProxylessNAS: Direct Neural Architecture Search on Target Task and Hardware [Cai et al., ICLR 2019]
- Incorporate Hardware Feedback into NAS
- Latency Prediction
- Diverse Platforms and Efficiency Constraints
- Once for All Network: Train 1019 networks at the same time
- Zero-Shot NAS
- Encoding Non-numerical Parameters
- NAAS outperforms human design
- Anycost GAN
- Once-for-All for Quantum AI

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-09.md`

# Lecture 09: Knowledge Distillation & Tiny-Model Augmentation

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `model_compression_and_precision`
- **Linked Why-Ladder Packets:** [`knowledge-distillation-capacity-transfer`](../why-ladder/knowledge-distillation-capacity-transfer.md)
- **Official Video:** https://www.youtube.com/watch?v=JIPaWplqj_A
- **Pinned Slide Text:** `raw-material/slides/text/lec-09.txt` (84 slides, SHA-256 `0d3e731c48702e05…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Distilling dark knowledge from soft teacher logits and intermediate features, self-distillation (Born-Again NNs), distillation for detection/segmentation/LLMs/VLMs, and NetAug capacity augmentation for tiny networks.

## Inspected Slide Milestones

- Knowledge Distillation
- Illustration of knowledge distillation
- What to match?
- Matching intermediate weights
- Matching intermediate attention maps
- Self and Online Distillation
- Online Distillation
- KD for Semantic Segmentation
- Interactive image editing demo
- Conventional Approach
- NetAug: Learning Curve
- NetAug: Transfer to Object Detection

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-10.md`

# Lecture 10: MCUNet: TinyML on Microcontrollers

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml`
- **Linked Why-Ladder Packets:** [`mcunet-sram-peak-activation-budgeting`](../why-ladder/mcunet-sram-peak-activation-budgeting.md), [`edge-hardware-co-design-naas`](../why-ladder/edge-hardware-co-design-naas.md)
- **Official Video:** https://www.youtube.com/watch?v=vyd1bFxPjL8
- **Pinned Slide Text:** `raw-material/slides/text/lec-10.txt` (93 slides, SHA-256 `22e6fef5d4945868…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Running CNNs under 256 KB SRAM and 1 MB Flash limits: system-algorithm co-design (MCUNet), two-stage memory-aware TinyNAS, and MCUNetV2 patch-based inference to break the early-layer peak-activation SRAM wall.

## Inspected Slide Milestones

- MCUNet and TinyML
- What is TinyML?
- Deep Learning Going “Tiny”
- Running CNNs on Microcontrollers
- DRAM/Flash
- MCUNet: System-Algorithm Co-design
- Problem: what is the right search space?
- Outperforming Manual & NAS Models
- In memory
- Tiny Object Detection
- Audio Deep Learning Applications on Tiny Devices
- CNN for Small-footprint Keyword Spotting

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-11.md`

# Lecture 11: TinyEngine & Parallel Processing

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `hardware_roofline_and_io_aware_execution`
- **Linked Why-Ladder Packets:** [`compiler-codegen-tinyengine-parallelism`](../why-ladder/compiler-codegen-tinyengine-parallelism.md)
- **Official Video:** https://www.youtube.com/watch?v=EHsWS2OYk0g
- **Pinned Slide Text:** `raw-material/slides/text/lec-11.txt` (79 slides, SHA-256 `8a58d3a044187dc1…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Ahead-of-time model-specific code generation (TinyEngine), memory-aware scheduling, in-place depthwise convolution, loop tiling, loop unrolling, SIMD, multithreading, CUDA/Tensor Cores, im2col, and Winograd convolution.

## Inspected Slide Milestones

- TinyEngine and Parallel Processing
- Introduction to Edge AI
- Challenge: Limited Resource on Edge Devices
- Memory Hierarchy
- Parallel Computing Techniques
- Loop Tiling
- Introduction to Instruction Set
- SIMD Programming
- CUDA Programming
- Matrix multiplication intrinsics (MMA)
- Inference Optimizations
- Depthwise Conv2d, 3x3

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-12.md`

# Lecture 12: Transformer and Large Language Models

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`gpu-profiling-cuda-graphs-flashattention`](../why-ladder/gpu-profiling-cuda-graphs-flashattention.md), [`paged-kv-cache-and-serving-memory`](../why-ladder/paged-kv-cache-and-serving-memory.md)
- **Official Video:** https://www.youtube.com/watch?v=q0WQyW1inqk
- **Pinned Slide Text:** `raw-material/slides/text/lec-12.txt` (87 slides, SHA-256 `fc4b4b9c19d518e4…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Transformer architecture, tokenization, causal attention masking, decoder-only GPT prefill vs. decode regimes, KV-cache bottlenecks, Multi-Query / Grouped-Query Attention, and multimodal LLMs.

## Inspected Slide Milestones

- Transformer and LLM
- I. Transformer Basics
- Transformer
- Multi-Head Attention (MHA)
- Transformer Block
- II. Transformer Design Variants
- Decoder-only (GPT)
- KV Cache Optimizations
- Scaling Up Unlocks More Capabilities
- Llama 3
- Multi-modal LLMs
- Vision Language Model

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-13.md`

# Lecture 13: LLM Quantization and Deployment Techniques

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`llm-outlier-quantization-awq-smoothquant`](../why-ladder/llm-outlier-quantization-awq-smoothquant.md), [`paged-kv-cache-and-serving-memory`](../why-ladder/paged-kv-cache-and-serving-memory.md)
- **Official Video:** https://www.youtube.com/watch?v=8TbTEyeQd8I
- **Pinned Slide Text:** `raw-material/slides/text/lec-13.txt` (83 slides, SHA-256 `0b624a981a9bcd01…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Systematic LLM activation outliers, SmoothQuant per-channel migration, Activation-Aware Weight Quantization (AWQ), QServe (W4A8KV4), PagedAttention KV-cache block mapping, prefix sharing, and continuous batching.

## Inspected Slide Milestones

- LLM Deployment Techniques
- Quantization
- Understanding the Quantization Difficulty of LLMs
- Ablation Study on the Migration Strength α
- SmoothQuant is Accurate and Efficient
- W4A16 for Single-batch serving
- AWQ: Activation-aware Weight Quantization MIT HAN Lab33
- AWQ: Activation-aware Weight Quantization MIT HAN Lab40
- QServe: W4A8KV4 Quantization and System Co-design for Eﬃcient LLM Serving
- Contextual Sparsity
- •Diﬀerent routing mechnisms
- •Time To First Token (TTFT): Measures how quickly users begin to see model output after

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-14.md`

# Lecture 14: LLM Post-Training, PEFT & Multimodal Adaptation

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`efficient-llm-post-training-peft`](../why-ladder/efficient-llm-post-training-peft.md)
- **Official Video:** https://www.youtube.com/watch?v=hd2vvVN4EO8
- **Pinned Slide Text:** `raw-material/slides/text/lec-14.txt` (88 slides, SHA-256 `95811b0141e99d64…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

RLHF and RL workflows for reasoning LLMs, parameter-efficient fine-tuning (BitFit, LoRA, QLoRA), visual language models (VILA, VILA-U), and prompt engineering for LLMs and diffusion.

## Inspected Slide Milestones

- LLM Post-Training
- Supervised Fine-Tuning (SFT)
- The Rise of Reasoning LLMs
- •Rollout consumes up to 85% of RL step time
- TinyTL: Lite Residual Learning
- LoRA
- Bit-Delta
- VILA: Visual Language Model
- VILA for Science
- VILA-U: Unified Visual Language Model
- VILA-U: Understanding Results
- Prompt Engineering for Language Models

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-15.md`

# Lecture 15: Long-Context LLMs & Unified Serving

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`long-context-sparse-attention-lserve`](../why-ladder/long-context-sparse-attention-lserve.md)
- **Official Video:** https://www.youtube.com/watch?v=_sHTMuOQY5A
- **Pinned Slide Text:** `raw-material/slides/text/lec-15.txt` (88 slides, SHA-256 `df710c2fff02b3f3…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

LongLoRA context extension, Needle-in-a-Haystack evaluation, StreamingLLM attention sinks for infinite streaming, DuoAttention (retrieval vs. streaming heads), and LServe hierarchical paging for unified long-context serving.

## Inspected Slide Milestones

- Long-Context LLM
- LongLoRA: Efficient Fine-Tuning of Long-Context LLMs
- KV Cache Optimizations
- The “Attention Sink” Phenomenon
- Streaming Performance
- Attention Sinks in Other Transformers
- DuoAttention: Fit 3.3 Million Tokens in a Single GPU
- Optimization-Based Identification of Retrieval Heads
- Decoding Memory and Latency Improvements
- The Limits of Previous Methods
- LServe: Unified Sparse Attention for Long-Context LLMs
- Reusable Page Selector

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-16.md`

# Lecture 16: Efficient Vision Transformers & Visual Autoregression

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`efficient-vit-and-diffusion-acceleration`](../why-ladder/efficient-vit-and-diffusion-acceleration.md)
- **Official Video:** https://www.youtube.com/watch?v=6nVaH8cZDqU
- **Pinned Slide Text:** `raw-material/slides/text/lec-16.txt` (109 slides, SHA-256 `26100c235612fb1f…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

High-resolution dense prediction bottlenecks, window & linear attention, EfficientViT-SAM, SparseViT, locality-aware parallel decoding, Visual Autoregressive modeling (VAR), and HART hybrid visual generation.

## Inspected Slide Milestones

- Vision Transformer
- Segment Anything
- Linear Attention
- EfficientViT-SAM
- From Perception to Generation
- Codebook in Vector Quantization
- Flexible Parallelized Autoregressive Modeling
- 1.Context Attention: lets tokens attend to past context
- How existing orders fail
- Visualizations
- VAR Image Generation: Challenges
- HART: Hybrid Image Tokenization

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-17.md`

# Lecture 17: Diffusion Models (Part I): Latent Compression & Linear Attention

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`efficient-vit-and-diffusion-acceleration`](../why-ladder/efficient-vit-and-diffusion-acceleration.md)
- **Official Video:** https://www.youtube.com/watch?v=Vpztdp3O0cg
- **Pinned Slide Text:** `raw-material/slides/text/lec-17.txt` (77 slides, SHA-256 `0516a414a805d253…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

DDPM foundations, conditional & latent diffusion, Deep Compression Autoencoder (DC-AE), SANA high-resolution linear-attention image generation, SANA-Video, ForeAct, and LongLive 2.0.

## Inspected Slide Milestones

- Diffusion Model
- https://cvpr2022-tutorial-diﬀusion-models.github.io
- https://stanford.edu/~shervine/teaching/cs-229/cheatsheet-supervised-learning
- Background
- Lecture Plan
- Denoising Diffusion Probabilistic Models (DDPM)
- q(xt|xt−1):=𝒩(xt;1−βtxt−1,βtI)
- Deﬁne ¯αt=
- Conditional Image Generation
- Latent Diffusion
- Deep Compression Autoencoder for
- Deep Compression Autoencoder (DC-AE)

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-18.md`

# Lecture 18: Diffusion Models (Part II): Sparse Video & W4A4 Quantization

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`efficient-vit-and-diffusion-acceleration`](../why-ladder/efficient-vit-and-diffusion-acceleration.md)
- **Official Video:** https://www.youtube.com/watch?v=211AhMi_Yds
- **Pinned Slide Text:** `raw-material/slides/text/lec-18.txt` (83 slides, SHA-256 `69c96fc591c43bed…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Sparse VideoGen for video diffusion acceleration, Radial Attention for long video generation, W4A4 quantization (SVDQuant) with outlier smoothing/low-rank branches, and progressive residual quantization.

## Inspected Slide Milestones

- Diffusion Model
- Two sparse patterns: spatial and temporal
- Faster and sharper than prior methods
- Similar tokens attend to one another
- Permutation is the source of gains
- Radial Attention mask: decaying diagonal width w.r.t frame distance
- Radial Attention can be seamlessly integrated into style LoRA
- Aggregate outliers with smoothing
- End-to-end efficiency evaluation
- Our DeltaQuant: leverage spatiotemporal similarities!
- Raw KV-cache resists low-bit quantization
- Big error cuts, tiny latency cost

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-19.md`

# Lecture 19: Distributed Training (Part I): Parallelism & Collective Comm

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `distributed_training_and_production_serving`
- **Linked Why-Ladder Packets:** [`distributed-parallelism-dp-tp-pp-zero`](../why-ladder/distributed-parallelism-dp-tp-pp-zero.md)
- **Official Video:** https://www.youtube.com/watch?v=pU6l6sDQ_SA
- **Pinned Slide Text:** `raw-material/slides/text/lec-19.txt` (103 slides, SHA-256 `9354f731879f050f…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Data, Tensor, Pipeline, and Sequence Parallelism; Parameter Server vs. Ring and Recursive-Halving All-Reduce; and ZeRO-1/2/3 & FSDP memory-state sharding.

## Inspected Slide Milestones

- Distributed Training
- 0 1 2 3 4 5 6 7 8 9
- Distributed Training is Necessary
- Parallelization Methods in Distributed Training
- Pipeline Parallelism
- GPU 2
- Parameter
- Communication Primitives
- Naive All-Reduce Implementation - Sequential
- Naive All-Reduce Implementation - Parallel Reduce
- Recursive Halving All Reduce
- Pipeline Parallelism Workflow

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.

## Source: `analysis/lectures/lec-22.md`

# Lecture 22: Distributed Training (Part II): Hybrid Parallelism, Gradient Compression & Delayed Updates

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026, Dec 1, 2026)
- **Theme:** `distributed_training_and_production_serving`
- **Linked MML Packet:** [`production-serving-and-distributed-training-ii`](../../mml/production-serving-and-distributed-training-ii.md)
- **Official Video:** https://www.youtube.com/watch?v=W0acduQHHjY
- **Pinned Slide PDF:** `raw-material/slides/pdfs/Lec20-Distributed-Training-II.pdf` (SHA-256 `f1abfc17cf00a63b…`, filename as published on MIT Han Lab Dropbox)
- **Pinned Slide Text:** `raw-material/slides/text/lec-22.txt` (76 slides, SHA-256 `554169bc2e1927d5…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Hybrid 2D/3D/2D-Sequence parallelism and automatic parallelization (Alpa inter-op DP + intra-op ILP); bandwidth vs. speed-of-light latency bottlenecks in distributed training; gradient pruning (Sparse Communication, Deep Gradient Compression with momentum correction and warm-up, PowerSGD low-rank factorization); gradient quantization (1-Bit SGD, Threshold Quantization, TernGrad); and Delayed Gradient Averaging (DGA) with staleness correction.

## Inspected Slide Milestones

- Slides 4–8: 2D (DP+PP, PP+TP, LongVILA 2D Sequence Parallelism) and 3D Parallelism (Megatron-LM / DeepSpeed)
- Slides 9–14: Alpa unified compiler — hierarchical inter-op (dynamic programming) and intra-op (0-1 ILP) search
- Slides 16–22: Communication bandwidth bottleneck (20 Gbps Ethernet) and network latency scaling (1us rack to 1s WAN: 1.4x wireless, 3.5x–5.8x cross-world slowdown)
- Slides 26–51: Sparse Communication & Deep Gradient Compression (DGC) — residual error feedback, momentum correction (accumulating velocity instead of raw gradients), warm-up sparsity, achieving 277x–608x compression across ResNet-110, AlexNet/VGG ImageNet, LM, and speech
- Slides 52–55: Sparse gradient densification during All-Reduce and PowerSGD low-rank matrix factorization (constant-cost All-Reduce)
- Slides 57–60: Gradient quantization — 1-Bit SGD with error accumulation, Threshold Quantization, and unbiased stochastic TernGrad
- Slides 62–74: Bandwidth vs. speed-of-light latency (162ms Shanghai–Boston), Delayed Gradient Averaging (DGA) overlapping D-step delayed communication with local compute via staleness correction `w = w - lr * (g - G[t-D] + avg_g)`

## Next Step

Read [`research/deep-surveys/production-serving-and-distributed-training-ii.md`](../../research/deep-surveys/production-serving-and-distributed-training-ii.md) and [`mml/production-serving-and-distributed-training-ii.md`](../../mml/production-serving-and-distributed-training-ii.md) for full derivations, plain-language mental models, and the Wave 4 Zero-GPU verification lab (`labs/lab12_production_serving_and_distributed_training_ii.py`).

## Source: `analysis/survey/sota-2026-efficient-ai-first-principles.md`

---
title: "MIT 6.5940 Efficient AI (Late 2026): 20-Subtheme First-Principles Frontier Atlas"
review_status: "draft_awaiting_meaning_review"
claims_allowed: false
coverage_window: "MIT 6.5940 Fall 2026 (19 lectures, 12 Zero-GPU labs) + 76 mined LinkedIn posts (49 from Jun-Dec 2026) + 3 Nov-Dec 2026 frontier briefs"
pinned_manifests:
  - "raw-material/frontier-sources/index.json"
  - "raw-material/uploaded/linkedin/index.json"
  - "data/exports/lab-verification-results.json"
---

# MIT 6.5940 Efficient AI (Late 2026): 20-Subtheme First-Principles Frontier Atlas

> **Draft Status:** `review_status: "draft_awaiting_meaning_review"` | `claims_allowed: false`
> Every figure below is tagged as `[Lab Check]`, `[Published Paper]`, `[Practitioner Post]`, or `[3-5 Year Outlook]`.

## Start Here: How Efficient AI Removes Hardware Bottlenecks (In 5 Plain Steps)

You do not need prior chip design or compiler training to read this atlas.
Modern AI models slow down for five concrete physical reasons, and each theme below attacks one of them directly:

1. **Stop waiting on memory wires:** Move data less often between slow High-Bandwidth Memory (HBM) and fast on-chip Static Random-Access Memory (SRAM).
2. **Cut bits on both weights and activations:** Shrink 16-bit numbers to 4-bit formats that execute natively on GPU FP4 tensor cores instead of paying 16-bit dequantization overhead.
3. **Fit activations inside tiny edge memory:** Slice early image layers into small patches so microcontrollers with 256 KB SRAM never overflow.
4. **Compress long-context and video memory:** Drop redundant KV-cache pages, combine streaming sinks with retrieval heads, and distill 50-step diffusion into 4–8 steps.
5. **Shard state and overlap wires across clusters:** Partition optimizer states, compress gradients, and separate prefill from decode so multi-GPU clusters stay busy.

---

## Theme 1: Hardware Roofline and IO-Aware Execution

### 1.1 Batch-1 Decode Arithmetic Intensity Wall
- **What happens:** Single-user text generation reads billions of model weights from HBM to perform only one matrix-vector multiply per token.
- **Why it works:** Measuring operational intensity (FLOPs per byte moved) immediately separates memory-bound decode from compute-bound prefill.
- **Why it breaks (`waiting_or_movement`):** Faster GPU math units sit idle whenever memory bandwidth caps how fast weights arrive.
- **Exact disproof test:** Measure Tensor Core utilization at batch size 1 decode; if utilization stays below 5%, adding raw FLOPs without shrinking bytes moved yields zero speedup.
- **3-Lens Evidence:** `[Lab Check]` `lab01` measured **0.34%** Tensor Core utilization at batch-1 decode.

### 1.2 SRAM-Tiled Attention (FlashAttention)
- **What happens:** Attention computes query-key blocks inside fast on-chip SRAM instead of writing the full quadratic score matrix to slow HBM.
- **Why it works:** Avoiding HBM round-trips cuts memory traffic linearly with sequence length while producing exact mathematical outputs.
- **Why it breaks (`waiting_or_movement`):** Tiles larger than available SRAM spill back to HBM and erase the speedup.
- **Exact disproof test:** Profile HBM bytes read/written at sequence length 4,096 with standard versus SRAM-tiled attention.
- **3-Lens Evidence:** `[Lab Check]` `lab01` cut HBM traffic **17.0x** at sequence length 4,096.

### 1.3 Native FP4 Tensor Cores vs. W4A16 Dequantization Overhead
- **What happens:** Checkpoints labeled NVFP4 behave completely differently depending on whether activations stay in 16-bit (`W4A16_NVFP4` via Marlin) or quantize to native 4-bit (`NVFP4` W4A4).
- **Why it works:** During compute-bound prefill, native W4A4 unlocks hardware FP4 tensor cores, whereas W4A16 pays extra dequantization instructions only to run 16-bit math.
- **Why it breaks (`waiting_or_movement`):** Shipping a W4A16 checkpoint assuming prefill speedup actually slows long-prompt prefill below BF16.
- **Exact disproof test:** Check `hf_quant_config.json` and time an 8,192-token prefill against BF16 on the exact serving GPU.
- **3-Lens Evidence:** `[Practitioner Post]` Mehmet Gokce (Dec 19, 2026) measured Nemotron 3 MoE experts on 8,192-token prefill: **106.9 ms** (`W4A16_NVFP4`, ~15% slower than BF16), **78.1 ms** (BF16), and **26.5 ms** (native W4A4 `NVFP4`, 1.5x–1.7x faster overall prefill) with no quality drop on 500 GSM8K and 500 MMLU-Pro items.

### 1.4 Unified-Memory Laptop Decode Scaling
- **What happens:** Quantizing 8B model weights to
