#!/usr/bin/env python3
"""Build 19 source-pinned per-lecture briefs, concept-atlas.json, and big-picture-map.md from inspected slides."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLIDES_DIR = ROOT / "raw-material" / "slides" / "text"
LEC_OUT = ROOT / "analysis" / "lectures"
CONCEPTS_OUT = ROOT / "analysis" / "concepts" / "concept-atlas.json"
BIG_PIC_OUT = ROOT / "analysis" / "throughlines" / "big-picture-map.md"

LECTURE_META = [
    (1, "Introduction: Frontier AI, Efficient by Design", "hardware_roofline_and_io_aware_execution", ["roofline-arithmetic-intensity-wall"],
     "Why efficient AI computing matters across both cloud data centers and edge platforms (MCUs, Jetson Orin/Thor, laptops), spanning image/video/code generation, TinyChat, VLMs, and the three pillars of deep learning efficiency.",
     "https://www.youtube.com/watch?v=tY75czj43_4"),
    (2, "Basics of Neural Networks & Efficiency Metrics", "hardware_roofline_and_io_aware_execution", ["roofline-arithmetic-intensity-wall", "gpu-profiling-cuda-graphs-flashattention"],
     "Core layer primitives (convolution, pooling, ResNet-50) and why #Parameters and MACs alone fail to predict wall-clock latency: latency vs. throughput, arithmetic intensity, memory-bandwidth walls, and Lab 0/1 foundations.",
     "https://www.youtube.com/watch?v=CzGTQseaM38"),
    (3, "Pruning and Sparsity (Part I)", "model_compression_and_precision", ["structured-nm-pruning-sparse-hardware"],
     "Pruning granularities (fine-grained, pattern, vector, kernel, channel) and synapse-importance criteria (magnitude, scaling-based, second-order OBD/OBS, percentage-of-zero, regression-based).",
     "https://www.youtube.com/watch?v=IlPSXPrchrM"),
    (4, "Pruning and Sparsity (Part II): Ratios & Sparse Hardware", "model_compression_and_precision", ["structured-nm-pruning-sparse-hardware"],
     "Finding per-layer pruning ratios (sensitivity analysis, AMC, NetAdapt), iterative pruning and fine-tuning, and hardware/system support for sparsity (EIE, CSC/CSR, 2:4 sparse MMA, weight-stationary dataflow, TorchSparse).",
     "https://www.youtube.com/watch?v=y-WU7PVj0cg"),
    (5, "Quantization (Part I): Number Formats & Linear Arithmetic", "model_compression_and_precision", ["linear-quantization-granularity-qat"],
     "Floating-point vs. integer formats, K-Means weight quantization (Deep Compression), affine linear quantization r = S(q - Z), and integer-only quantized matrix multiplication and fully-connected layers.",
     "https://www.youtube.com/watch?v=Qg_3N8pdK9s"),
    (6, "Quantization (Part II): Granularity, PTQ, QAT & Mixed Precision", "model_compression_and_precision", ["linear-quantization-granularity-qat"],
     "Quantized convolution, Post-Training Quantization (PTQ), per-tensor/channel/group granularity, dynamic-range calibration (Min-Max, KL/entropy, MSE), Quantization-Aware Training (QAT & STE), Binary/Ternary (BNN/TTQ), and HAQ mixed precision.",
     "https://www.youtube.com/watch?v=lPKZZyQxQXY"),
    (7, "Neural Architecture Search (Part I): Primitives & Search Spaces", "hardware_aware_search_and_extreme_edge_tinyml", ["once-for-all-supernet-decoupled-nas", "edge-hardware-co-design-naas"],
     "Efficiency-accuracy frontiers, primitive ops (group conv, depthwise separable conv, inverted bottleneck), classic mobile blocks, and transitioning from manual design to automated NAS search spaces and search strategies.",
     "https://www.youtube.com/watch?v=47nNIPj3B98"),
    (8, "Neural Architecture Search (Part II): Once-for-All & NAAS", "hardware_aware_search_and_extreme_edge_tinyml", ["once-for-all-supernet-decoupled-nas", "edge-hardware-co-design-naas"],
     "Fast accuracy estimation via weight-sharing supernets, decoupling training from hardware search with Once-for-All (OFA) progressive shrinking across diverse devices, and joint model-accelerator search (NAAS).",
     "https://www.youtube.com/watch?v=vQ6YFJ2FlM4"),
    (9, "Knowledge Distillation & Tiny-Model Augmentation", "model_compression_and_precision", ["knowledge-distillation-capacity-transfer"],
     "Distilling dark knowledge from soft teacher logits and intermediate features, self-distillation (Born-Again NNs), distillation for detection/segmentation/LLMs/VLMs, and NetAug capacity augmentation for tiny networks.",
     "https://www.youtube.com/watch?v=JIPaWplqj_A"),
    (10, "MCUNet: TinyML on Microcontrollers", "hardware_aware_search_and_extreme_edge_tinyml", ["mcunet-sram-peak-activation-budgeting", "edge-hardware-co-design-naas"],
     "Running CNNs under 256 KB SRAM and 1 MB Flash limits: system-algorithm co-design (MCUNet), two-stage memory-aware TinyNAS, and MCUNetV2 patch-based inference to break the early-layer peak-activation SRAM wall.",
     "https://www.youtube.com/watch?v=vyd1bFxPjL8"),
    (11, "TinyEngine & Parallel Processing", "hardware_roofline_and_io_aware_execution", ["compiler-codegen-tinyengine-parallelism"],
     "Ahead-of-time model-specific code generation (TinyEngine), memory-aware scheduling, in-place depthwise convolution, loop tiling, loop unrolling, SIMD, multithreading, CUDA/Tensor Cores, im2col, and Winograd convolution.",
     "https://www.youtube.com/watch?v=EHsWS2OYk0g"),
    (12, "Transformer and Large Language Models", "efficient_generative_ai_llms_vits_diffusion", ["gpu-profiling-cuda-graphs-flashattention", "paged-kv-cache-and-serving-memory"],
     "Transformer architecture, tokenization, causal attention masking, decoder-only GPT prefill vs. decode regimes, KV-cache bottlenecks, Multi-Query / Grouped-Query Attention, and multimodal LLMs.",
     "https://www.youtube.com/watch?v=q0WQyW1inqk"),
    (13, "LLM Quantization and Deployment Techniques", "efficient_generative_ai_llms_vits_diffusion", ["llm-outlier-quantization-awq-smoothquant", "paged-kv-cache-and-serving-memory"],
     "Systematic LLM activation outliers, SmoothQuant per-channel migration, Activation-Aware Weight Quantization (AWQ), QServe (W4A8KV4), PagedAttention KV-cache block mapping, prefix sharing, and continuous batching.",
     "https://www.youtube.com/watch?v=8TbTEyeQd8I"),
    (14, "LLM Post-Training, PEFT & Multimodal Adaptation", "efficient_generative_ai_llms_vits_diffusion", ["efficient-llm-post-training-peft"],
     "RLHF and RL workflows for reasoning LLMs, parameter-efficient fine-tuning (BitFit, LoRA, QLoRA), visual language models (VILA, VILA-U), and prompt engineering for LLMs and diffusion.",
     "https://www.youtube.com/watch?v=hd2vvVN4EO8"),
    (15, "Long-Context LLMs & Unified Serving", "efficient_generative_ai_llms_vits_diffusion", ["long-context-sparse-attention-lserve"],
     "LongLoRA context extension, Needle-in-a-Haystack evaluation, StreamingLLM attention sinks for infinite streaming, DuoAttention (retrieval vs. streaming heads), and LServe hierarchical paging for unified long-context serving.",
     "https://www.youtube.com/watch?v=_sHTMuOQY5A"),
    (16, "Efficient Vision Transformers & Visual Autoregression", "efficient_generative_ai_llms_vits_diffusion", ["efficient-vit-and-diffusion-acceleration"],
     "High-resolution dense prediction bottlenecks, window & linear attention, EfficientViT-SAM, SparseViT, locality-aware parallel decoding, Visual Autoregressive modeling (VAR), and HART hybrid visual generation.",
     "https://www.youtube.com/watch?v=6nVaH8cZDqU"),
    (17, "Diffusion Models (Part I): Latent Compression & Linear Attention", "efficient_generative_ai_llms_vits_diffusion", ["efficient-vit-and-diffusion-acceleration"],
     "DDPM foundations, conditional & latent diffusion, Deep Compression Autoencoder (DC-AE), SANA high-resolution linear-attention image generation, SANA-Video, ForeAct, and LongLive 2.0.",
     "https://www.youtube.com/watch?v=Vpztdp3O0cg"),
    (18, "Diffusion Models (Part II): Sparse Video & W4A4 Quantization", "efficient_generative_ai_llms_vits_diffusion", ["efficient-vit-and-diffusion-acceleration"],
     "Sparse VideoGen for video diffusion acceleration, Radial Attention for long video generation, W4A4 quantization (SVDQuant) with outlier smoothing/low-rank branches, and progressive residual quantization.",
     "https://www.youtube.com/watch?v=211AhMi_Yds"),
    (19, "Distributed Training (Part I): Parallelism & Collective Comm", "distributed_training_and_production_serving", ["distributed-parallelism-dp-tp-pp-zero"],
     "Data, Tensor, Pipeline, and Sequence Parallelism; Parameter Server vs. Ring and Recursive-Halving All-Reduce; and ZeRO-1/2/3 & FSDP memory-state sharding.",
     "https://www.youtube.com/watch?v=pU6l6sDQ_SA"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_slide_headings(txt_path: Path, max_headings: int = 12) -> tuple[int, list[str]]:
    raw = txt_path.read_text(encoding="utf-8")
    slides = [s.strip() for s in raw.split("--- Slide ") if s.strip()]
    headings: list[str] = []
    seen: set[str] = set()
    for s in slides:
        lines = [l.strip() for l in s.splitlines()[1:] if l.strip()]
        cand = ""
        for l in lines[:4]:
            low = l.lower()
            if "efficientml.ai" in low or "6.5940" in low or "image generated by sana" in low:
                continue
            if len(l) < 4 or re.fullmatch(r"\d+", l):
                continue
            cand = re.sub(r"\s+", " ", l)[:100]
            break
        if cand and cand not in seen:
            seen.add(cand)
            headings.append(cand)
    step = max(1, len(headings) // max_headings) if len(headings) > max_headings else 1
    return len(slides), headings[::step][:max_headings]


def main() -> int:
    LEC_OUT.mkdir(parents=True, exist_ok=True)
    CONCEPTS_OUT.parent.mkdir(parents=True, exist_ok=True)
    BIG_PIC_OUT.parent.mkdir(parents=True, exist_ok=True)

    atlas_lectures = []
    for num, title, theme_id, subthemes, summary, video_url in LECTURE_META:
        slide_txt = SLIDES_DIR / f"lec-{num:02d}.txt"
        slide_sha = sha256_file(slide_txt) if slide_txt.exists() else "missing"
        slide_count, headings = extract_slide_headings(slide_txt) if slide_txt.exists() else (0, [])

        md_lines = [
            f"# Lecture {num:02d}: {title}",
            "",
            f"- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)",
            f"- **Theme:** `{theme_id}`",
            f"- **Linked Why-Ladder Packets:** " + ", ".join(f"[`{s}`](../why-ladder/{s}.md)" for s in subthemes),
            f"- **Official Video:** {video_url}",
            f"- **Pinned Slide Text:** `raw-material/slides/text/lec-{num:02d}.txt` ({slide_count} slides, SHA-256 `{slide_sha[:16]}…`)",
            f"- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)",
            "",
            "## First-Principles Focus",
            "",
            summary,
            "",
            "## Inspected Slide Milestones",
            "",
        ]
        for h in headings:
            md_lines.append(f"- {h}")
        md_lines.extend([
            "",
            "## Next Step",
            "",
            "Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.",
            "",
        ])
        out_md = LEC_OUT / f"lec-{num:02d}.md"
        out_md.write_text("\n".join(md_lines), encoding="utf-8")

        atlas_lectures.append({
            "lecture_number": num,
            "title": title,
            "theme_id": theme_id,
            "subthemes": subthemes,
            "slide_count": slide_count,
            "slide_text_path": f"raw-material/slides/text/lec-{num:02d}.txt",
            "slide_text_sha256": slide_sha,
            "video_url": video_url,
            "brief_path": f"analysis/lectures/lec-{num:02d}.md",
            "summary": summary,
            "sample_slide_headings": headings,
        })

    # Write concept-atlas.json combining themes, subthemes, lectures, and why-ladder packets
    themes = json.loads((ROOT / "analysis" / "themes" / "theme-map.json").read_text(encoding="utf-8"))["themes"]
    subthemes = json.loads((ROOT / "analysis" / "themes" / "subtheme-map.json").read_text(encoding="utf-8"))["subthemes"]
    concept_atlas = {
        "course": "MIT 6.5940: TinyML and Efficient AI Computing (Fall 2026)",
        "theme_count": len(themes),
        "subtheme_count": len(subthemes),
        "lecture_count": len(atlas_lectures),
        "themes": themes,
        "subthemes": subthemes,
        "lectures": atlas_lectures,
    }
    CONCEPTS_OUT.write_text(json.dumps(concept_atlas, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    big_pic = [
        "# MIT 6.5940 (Fall 2026) — Big-Picture First-Principles Map",
        "",
        "Every technique in MIT 6.5940 (*TinyML and Efficient AI Computing*) attacks one of five fundamental physical or information limits:",
        "",
        "1. **Hardware Roofline & IO-Aware Execution (`waiting_or_movement`, `boundary_constraint`)** — Lectures 1, 2, 11 · Labs 0–1",
        "   - Arithmetic intensity vs. HBM bandwidth, CUDA Graph capture, FlashAttention SRAM tiling, and TinyEngine ahead-of-time codegen.",
        "2. **Model Compression & Precision (`information`, `waiting_or_movement`, `sample_support`)** — Lectures 3–6, 9 · Labs 2 & 4",
        "   - Structured / 2:4 N:M pruning, per-channel/per-group linear quantization & QAT, and dark-knowledge distillation + NetAug.",
        "3. **Hardware-Aware Search & Extreme-Edge TinyML (`boundary_constraint`, `sample_support`)** — Lectures 7–8, 10 · Lab 3",
        "   - Once-for-All weight-sharing supernets, MCUNet/MCUNetV2 patch-based SRAM budgeting, and joint model-accelerator NAAS.",
        "4. **Efficient Generative AI: LLMs, Long Context, ViTs & Diffusion (`waiting_or_movement`, `information`, `sample_support`)** — Lectures 12–18 · Lab 5",
        "   - SmoothQuant & AWQ outlier handling, PagedAttention KV-cache blocks, LoRA/QLoRA/RL post-training, StreamingLLM/DuoAttention/LServe, EfficientViT, DC-AE, SANA, Sparse VideoGen, Radial Attention, and W4A4 SVDQuant.",
        "5. **Distributed Training & Production Serving (`feedback_or_delay`, `waiting_or_movement`)** — Lecture 19 (+ upcoming L20–L22)",
        "   - 3D parallelism (DP, TP, PP, Sequence Parallelism), Ring/Recursive-Halving All-Reduce, and ZeRO/FSDP state sharding.",
        "",
        "See [`analysis/why-ladder/INDEX.md`](../why-ladder/INDEX.md) for all 15 validated MML plain-language packets and [`experiments/run_all.py`](../../experiments/run_all.py) for deterministic zero-GPU verification labs.",
        "",
    ]
    BIG_PIC_OUT.write_text("\n".join(big_pic), encoding="utf-8")
    print(f"Wrote 19 lecture briefs, {CONCEPTS_OUT.relative_to(ROOT)}, and {BIG_PIC_OUT.relative_to(ROOT)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
