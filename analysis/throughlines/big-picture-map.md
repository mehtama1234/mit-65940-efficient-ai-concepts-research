# MIT 6.5940 (Fall 2026) — Big-Picture First-Principles Map

Every technique in MIT 6.5940 (*TinyML and Efficient AI Computing*) attacks one of five fundamental physical or information limits:

1. **Hardware Roofline & IO-Aware Execution (`waiting_or_movement`, `boundary_constraint`)** — Lectures 1, 2, 11 · Labs 0–1
   - Arithmetic intensity vs. HBM bandwidth, CUDA Graph capture, FlashAttention SRAM tiling, and TinyEngine ahead-of-time codegen.
2. **Model Compression & Precision (`information`, `waiting_or_movement`, `sample_support`)** — Lectures 3–6, 9 · Labs 2 & 4
   - Structured / 2:4 N:M pruning, per-channel/per-group linear quantization & QAT, and dark-knowledge distillation + NetAug.
3. **Hardware-Aware Search & Extreme-Edge TinyML (`boundary_constraint`, `sample_support`)** — Lectures 7–8, 10 · Lab 3
   - Once-for-All weight-sharing supernets, MCUNet/MCUNetV2 patch-based SRAM budgeting, and joint model-accelerator NAAS.
4. **Efficient Generative AI: LLMs, Long Context, ViTs & Diffusion (`waiting_or_movement`, `information`, `sample_support`)** — Lectures 12–18 · Lab 5
   - SmoothQuant & AWQ outlier handling, PagedAttention KV-cache blocks, LoRA/QLoRA/RL post-training, StreamingLLM/DuoAttention/LServe, EfficientViT, DC-AE, SANA, Sparse VideoGen, Radial Attention, and W4A4 SVDQuant.
5. **Distributed Training & Production Serving (`feedback_or_delay`, `waiting_or_movement`)** — Lecture 19 (+ upcoming L20–L22)
   - 3D parallelism (DP, TP, PP, Sequence Parallelism), Ring/Recursive-Halving All-Reduce, and ZeRO/FSDP state sharding.

See [`analysis/why-ladder/INDEX.md`](../why-ladder/INDEX.md) for all 15 validated MML plain-language packets and [`experiments/run_all.py`](../../experiments/run_all.py) for deterministic zero-GPU verification labs.
