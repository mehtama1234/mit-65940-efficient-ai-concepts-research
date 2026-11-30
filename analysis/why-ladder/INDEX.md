# Why-Ladder & MML First-Principles Briefs

- **Total briefs:** 15
- **Review status:** `draft_awaiting_meaning_review` (15)
- **Fundamental limits:** `waiting_or_movement` (5), `boundary_constraint` (3), `sample_support` (3), `information` (3), `feedback_or_delay` (1)

> Draft briefs remain `draft_awaiting_meaning_review` (`claims_allowed: false`) until a human runs `python3 scripts/why_ladder.py review <packet.json> --decision accept`.

## Flagship (15)

| Topic | Brief | Fundamental Limit | Source | Status |
|---|---|---|---|---|
| Compiler-Level Codegen & Patch-Based Execution (TinyEngine) | [compiler-codegen-tinyengine-parallelism.md](compiler-codegen-tinyengine-parallelism.md) | `boundary_constraint` | `raw-material/slides/text/lec-11.txt` | `draft_awaiting_meaning_review` |
| 3D Distributed Training Parallelism (DP, TP, PP, ZeRO) & Communication Overlap | [distributed-parallelism-dp-tp-pp-zero.md](distributed-parallelism-dp-tp-pp-zero.md) | `feedback_or_delay` | `raw-material/slides/text/lec-19.txt` | `draft_awaiting_meaning_review` |
| Joint Model-Accelerator Co-Design (NAAS & Depthwise Primitives) | [edge-hardware-co-design-naas.md](edge-hardware-co-design-naas.md) | `boundary_constraint` | `raw-material/slides/text/lec-08.txt` | `draft_awaiting_meaning_review` |
| Memory-Efficient LLM Post-Training, Low-Rank Adaptation & Alignment | [efficient-llm-post-training-peft.md](efficient-llm-post-training-peft.md) | `sample_support` | `raw-material/slides/text/lec-14.txt` | `draft_awaiting_meaning_review` |
| Linear-Attention ViTs & Diffusion Acceleration (DC-AE, SANA, Sparse VideoGen & W4A4) | [efficient-vit-and-diffusion-acceleration.md](efficient-vit-and-diffusion-acceleration.md) | `information` | `raw-material/slides/text/lec-17.txt` | `draft_awaiting_meaning_review` |
| GPU Profiling, Kernel Launch Overhead & IO-Aware FlashAttention | [gpu-profiling-cuda-graphs-flashattention.md](gpu-profiling-cuda-graphs-flashattention.md) | `waiting_or_movement` | `raw-material/slides/text/lec-02.txt` | `draft_awaiting_meaning_review` |
| Knowledge Distillation & Dark-Knowledge Capacity Transfer | [knowledge-distillation-capacity-transfer.md](knowledge-distillation-capacity-transfer.md) | `sample_support` | `raw-material/slides/text/lec-09.txt` | `draft_awaiting_meaning_review` |
| Linear Quantization Granularity, Dynamic Range & QAT | [linear-quantization-granularity-qat.md](linear-quantization-granularity-qat.md) | `information` | `raw-material/slides/text/lec-06.txt` | `draft_awaiting_meaning_review` |
| LLM Activation Outliers, SmoothQuant & Activation-Aware Weight Quantization (AWQ) | [llm-outlier-quantization-awq-smoothquant.md](llm-outlier-quantization-awq-smoothquant.md) | `information` | `raw-material/slides/text/lec-13.txt` | `draft_awaiting_meaning_review` |
| Long-Context Attention Sinks, Streaming & Unified Serving (LServe) | [long-context-sparse-attention-lserve.md](long-context-sparse-attention-lserve.md) | `waiting_or_movement` | `raw-material/slides/text/lec-15.txt` | `draft_awaiting_meaning_review` |
| MCUNet & Peak-Activation SRAM Budgeting on Microcontrollers | [mcunet-sram-peak-activation-budgeting.md](mcunet-sram-peak-activation-budgeting.md) | `boundary_constraint` | `raw-material/slides/text/lec-10.txt` | `draft_awaiting_meaning_review` |
| Once-for-All Supernets & Decoupled Hardware-Aware NAS | [once-for-all-supernet-decoupled-nas.md](once-for-all-supernet-decoupled-nas.md) | `sample_support` | `raw-material/slides/text/lec-08.txt` | `draft_awaiting_meaning_review` |
| Paged KV-Cache, Block Mapping & Continuous Batching in LLM Serving | [paged-kv-cache-and-serving-memory.md](paged-kv-cache-and-serving-memory.md) | `waiting_or_movement` | `raw-material/slides/text/lec-13.txt` | `draft_awaiting_meaning_review` |
| Roofline Arithmetic Intensity & Memory-Bandwidth Walls | [roofline-arithmetic-intensity-wall.md](roofline-arithmetic-intensity-wall.md) | `waiting_or_movement` | `raw-material/slides/text/lec-02.txt` | `draft_awaiting_meaning_review` |
| Unstructured vs. Structured N:M Pruning & Sparse Hardware PEs | [structured-nm-pruning-sparse-hardware.md](structured-nm-pruning-sparse-hardware.md) | `waiting_or_movement` | `raw-material/slides/text/lec-04.txt` | `draft_awaiting_meaning_review` |
