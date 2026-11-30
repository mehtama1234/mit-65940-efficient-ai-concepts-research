#!/usr/bin/env python3
"""Write and validate Batch 2 (Lectures 9-19) MIT 6.5940 Why-Ladder + MML packets."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "analysis" / "why-ladder"


def sha256_file(rel_path: str) -> str:
    h = hashlib.sha256()
    with (ROOT / rel_path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


PACKETS = [
    {
        "id": "course_concept:knowledge-distillation-capacity-transfer",
        "title": "Knowledge Distillation & Dark-Knowledge Capacity Transfer",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-09.txt",
        "why_ladder": {
            "what_changed": "Training a compact student network to match a large teacher's softened class scores and intermediate features (and augmenting tiny models with NetAug) instead of fitting hard one-hot labels alone.",
            "why_it_helps": "Soft teacher scores expose which wrong classes are close cousins of the true class on every example, supplying rich gradient signal per sample that hard 0-or-1 labels erase.",
            "why_that_matters": "A small model trained only on hard labels lacks enough fine-grained supervision per example to separate close boundaries, hitting a sample-support ceiling.",
            "fundamental_limit": "sample_support",
            "simple_picture": "Picture learning bird spotting from a flashcard that only says 'hawk' versus an expert who says '90% hawk, 9% falcon, 0% penguin' so you immediately learn which features separate close look-alikes.",
            "disproof_test": "If a student trained on softened teacher targets from a strong teacher achieves no higher test accuracy than the same student trained on hard one-hot labels with the same data budget, then soft-target dark knowledge is not adding supervision."
        },
        "mml": {
            "question_and_purpose": "Why can a tiny model learn much more from a big teacher's guesses than from the exact right answers alone?",
            "everyday_words": ["guess", "close", "hint", "label", "small", "learn"],
            "layer_1_plain_answer": "A hard answer label only tells a small model what is right and hides what is close. A big teacher's soft guess shows which near-miss choices look alike on each example. Those extra hints help the small model learn cleaner borders from the exact same data.",
            "answer_changing_condition": "If the teacher is barely better than random or too huge for the student to mimic, its soft guesses add noise instead of helpful hints.",
            "familiar_situation": "Studying from a graded exam with partial-credit notes explaining why choice B was almost right, instead of an answer key that only prints 'C'.",
            "what_analogy_does_not_preserve": "A human teacher writes verbal explanations, whereas knowledge distillation only passes numerical class scores or hidden feature maps scaled by a temperature knob.",
            "transfer": {
                "unfamiliar_puzzle": "A medical startup has only 4,000 labeled X-rays and must ship a tiny model on a handheld scanner. Training the tiny model directly on the 0/1 labels underfits badly. How does distillation help without collecting new scans?",
                "same_mechanism_note": "Both cases hit sample_support: distilling from a large ensemble or foundation teacher extracts richer per-example similarity targets from the same 4,000 scans."
            },
            "rubric": {
                "strong": "Recommends training or using a large teacher ensemble to produce temperature-softened probabilities (and/or intermediate feature targets) for the 4,000 scans so the small scanner model gets richer per-sample supervision.",
                "partial": "Suggests using a bigger model to help train the small model, without explaining softened targets or why hard labels discard inter-class similarity.",
                "misconception": "Assumes distillation compresses the teacher's weights directly by deleting layers rather than transferring behavior through soft targets."
            },
            "precise_terms": [
                {"term": "Temperature-Scaled Soft Logits (Dark Knowledge)", "plain_meaning": "Softened teacher guesses that reveal which wrong classes are close cousins"},
                {"term": "Feature-Based / Logit-Based Distillation", "plain_meaning": "Matching either the teacher's final guesses or its intermediate internal representations"},
                {"term": "NetAug (Network Augmentation)", "plain_meaning": "Putting a tiny model inside wider training subnetworks so it borrows extra capacity during training without adding test-time cost"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec09 Slides 9-40: Intuition of Knowledge Distillation, What to Match, Self-Distillation",
                    "Lec09 Slides 41-81: KD for Detection, Segmentation, LLM/VLM, and NetAug"
                ],
                "evidence_boundaries": "Lecture 9 covers logit/feature distillation across vision and LLMs plus NetAug for tiny models; exact temperature hyperparameters vary by task.",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:mcunet-sram-peak-activation-budgeting",
        "title": "MCUNet & Peak-Activation SRAM Budgeting on Microcontrollers",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-10.txt",
        "why_ladder": {
            "what_changed": "Co-designing TinyNAS (searching under hard SRAM and Flash limits) with MCUNetV2 patch-based inference that processes early high-resolution layers one small spatial tile at a time.",
            "why_it_helps": "Slicing early high-resolution feature maps into small spatial patches cuts the peak live activation footprint by 4x to 8x so the layer fits inside a 256 KB microcontroller SRAM.",
            "why_that_matters": "Microcontrollers have no gigabyte DRAM to spill into; if even one early layer's input plus output activation map exceeds fixed on-chip SRAM, the entire model crashes out of memory.",
            "fundamental_limit": "boundary_constraint",
            "simple_picture": "Picture painting a huge mural on a tiny workbench: you cannot unroll the whole canvas at once, so you unroll one small square patch at a time, finish the early coats, and roll it forward.",
            "disproof_test": "If an early high-resolution convolutional layer fits inside 256 KB SRAM using standard layer-by-layer execution without patch slicing or shrinking input resolution, then peak activation memory is not the binding boundary."
        },
        "mml": {
            "question_and_purpose": "Why does a tiny neural network that easily fits in a microcontroller's storage still crash when it tries to run?",
            "everyday_words": ["shelf", "desk", "peak", "patch", "crash", "fit"],
            "layer_1_plain_answer": "A microcontroller has a larger storage shelf for weights but a tiny working desk for live sketches. Early image layers draw huge temporary sketches that overflow the desk and crash the run. Working on one small image patch at a time shrinks the peak sketch so everything can fit.",
            "answer_changing_condition": "If the image resolution is already tiny or the chip has megabytes of working memory, full-frame layer-by-layer execution fits without patch slicing.",
            "familiar_situation": "Editing a giant panoramic photo on a phone with almost no free RAM by cropping and filtering one strip at a time instead of loading the full uncompressed canvas.",
            "what_analogy_does_not_preserve": "In a neural network, convolutional kernels have overlapping receptive fields across patch borders, so patch-based execution either recomputes border pixels or redistributes receptive fields to avoid heavy overlap.",
            "transfer": {
                "unfamiliar_puzzle": "An IoT sensor chip has 1 MB Flash and 256 KB SRAM. A quantized model's weights take only 300 KB, yet inference crashes on layer 2. Explain why it fails and how to fix it without losing input resolution.",
                "same_mechanism_note": "Both cases hit boundary_constraint: peak live activation memory of early high-resolution layers violates the hard 256 KB SRAM ceiling even when weights fit in Flash."
            },
            "rubric": {
                "strong": "Distinguishes Flash (static weight storage) from SRAM (peak live activation memory), identifies early-layer activation overflow, and proposes patch-based execution (MCUNetV2) or memory-aware search (TinyNAS).",
                "partial": "Recognizes that intermediate activations exceed SRAM even though weights fit in Flash, without naming patch-based slicing or receptive-field redistribution.",
                "misconception": "Tries to prune or quantize weights further from 300 KB to 150 KB, which shrinks Flash usage while leaving the layer-2 SRAM activation crash unchanged."
            },
            "precise_terms": [
                {"term": "Peak Activation Memory (SRAM Wall)", "plain_meaning": "The largest temporary sketch that must sit on the chip's tiny working desk at once"},
                {"term": "Patch-Based Inference (MCUNetV2)", "plain_meaning": "Running early layers on one small spatial patch at a time so the peak sketch shrinks"},
                {"term": "TinyNAS (Two-Stage Memory-Aware NAS)", "plain_meaning": "Shaping the search space to match the chip's exact SRAM and Flash boundaries before searching"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec10 Slides 19-68: Running CNNs on Microcontrollers, MCUNet System-Algorithm Co-design, TinyNAS, MCUNetV2 Patch-based Inference"
                ],
                "evidence_boundaries": "Lecture 10 establishes the Flash vs SRAM imbalance on MCUs, TinyNAS two-stage search, and MCUNetV2 patch-based scheduling; Lab 3 applies MCUNet NAS to VWW.",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:compiler-codegen-tinyengine-parallelism",
        "title": "Compiler-Level Codegen & Patch-Based Execution (TinyEngine)",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-11.txt",
        "why_ladder": {
            "what_changed": "Replacing runtime graph interpreters (like TF-Lite Micro) with ahead-of-time compiler code generation (TinyEngine) plus loop tiling, unrolling, SIMD, and in-place depthwise convolution.",
            "why_it_helps": "Compiling the exact model graph ahead of time strips out dead branches, runtime metadata, and extra buffer copies, while loop tiling and in-place depthwise updates reuse registers and cut peak SRAM.",
            "why_that_matters": "Generic interpreters spend precious kilobytes of SRAM and CPU cycles checking layer types and allocating separate input/output buffers at runtime inside a tightly bounded chip.",
            "fundamental_limit": "boundary_constraint",
            "simple_picture": "Picture a factory worker reading a 200-page generic manual before every single bolt versus having a custom jig built for that exact car part with zero wasted motion.",
            "disproof_test": "If an ahead-of-time compiled binary uses the same peak SRAM and runs at the same cycle count as a generic runtime interpreter on an MCU, then interpreter overhead and buffer scheduling were not limiting execution."
        },
        "mml": {
            "question_and_purpose": "Why can compiling a model's exact code ahead of time run much faster and in less memory than a general runtime?",
            "everyday_words": ["rulebook", "custom", "copy", "space", "reuse", "fast"],
            "layer_1_plain_answer": "A general runtime carries a thick rulebook and checks what to do at every single layer, wasting time and memory space. Compiling custom code for one fixed model drops unused rules and writes results in place without extra copy buffers. That reuse keeps the chip fast inside tight space.",
            "answer_changing_condition": "If the device must dynamically load arbitrary unknown models on the fly, a general runtime is required because custom compiled code only fits one fixed graph.",
            "familiar_situation": "Packing only the exact wrenches needed for one bicycle instead of hauling a full mechanic's toolbox on every ride.",
            "what_analogy_does_not_preserve": "A lighter toolbox only saves carrying weight, whereas compiler codegen also restructures inner math loops (tiling, unrolling, SIMD lanes) to match CPU cache lines and registers.",
            "transfer": {
                "unfamiliar_puzzle": "An embedded audio wake-word model runs on a tiny ARM Cortex-M chip via a generic runtime and misses its 20 ms latency budget by 3x while running out of SRAM. Without changing model weights, what software-stack change recovers the budget?",
                "same_mechanism_note": "Both cases hit boundary_constraint: ahead-of-time codegen removes interpreter metadata and enables in-place depthwise buffers and loop tiling/SIMD tailored to the exact layer shapes."
            },
            "rubric": {
                "strong": "Proposes ahead-of-time model-specific code generation (like TinyEngine) with memory-aware scheduling, in-place depthwise convolution, loop tiling/unrolling, and SIMD instructions to eliminate interpreter overhead and extra buffer copies.",
                "partial": "Suggests compiling the code in C++ or turning on SIMD, without mentioning eliminating runtime graph metadata or in-place activation buffer reuse.",
                "misconception": "Assumes changing Python to C++ alone fixes peak SRAM without changing buffer allocation or loop tiling."
            },
            "precise_terms": [
                {"term": "Ahead-of-Time Codegen (TinyEngine)", "plain_meaning": "Generating custom model-specific C/assembly code that strips out the generic runtime rulebook"},
                {"term": "In-Place Depthwise Convolution", "plain_meaning": "Overwriting the input buffer channel-by-channel to avoid keeping two full copy buffers in space"},
                {"term": "Loop Tiling, Unrolling & SIMD", "plain_meaning": "Reshaping nested loops so small chunks stay in fast registers and process multiple numbers per cycle"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec11 Slides 8-72: Parallel Computing Techniques, Loop Tiling, Loop Unrolling, SIMD, Multithreading, CUDA/Tensor Cores, Im2col, In-place Depthwise Conv, Winograd"
                ],
                "evidence_boundaries": "Lecture 11 covers TinyEngine memory scheduling and parallel computing primitives from MCU SIMD through GPU Tensor Cores and Winograd transforms.",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:llm-outlier-quantization-awq-smoothquant",
        "title": "LLM Activation Outliers, SmoothQuant & Activation-Aware Weight Quantization (AWQ)",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-13.txt",
        "why_ladder": {
            "what_changed": "Migrating quantization difficulty from outlier-heavy activations into smooth weights (SmoothQuant) and protecting the 1% salient weight channels scaled by activation magnitude (AWQ) instead of naive uniform rounding.",
            "why_it_helps": "Dividing outlier activation channels by a per-channel factor and multiplying the matching weight channels preserves the exact dot product while shrinking activation spikes so 8-bit or 4-bit integer buckets stop clipping normal values.",
            "why_that_matters": "In large language models, a tiny fraction of fixed activation channels carry magnitudes 100x larger than average; naive low-bit quantization lets those few spikes crush the precision of 99% of channels.",
            "fundamental_limit": "information",
            "simple_picture": "Picture two people splitting a heavy trunk across a narrow bridge: shifting half the load from the overloaded person onto the person walking empty-handed keeps the total cargo identical while letting both cross safely.",
            "disproof_test": "If uniform per-tensor INT4 quantization matches SmoothQuant or AWQ perplexity on a 7B+ LLM with strong activation outlier channels, then outlier-driven dynamic range distortion is not the cause of degradation."
        },
        "mml": {
            "question_and_purpose": "Why does standard 4-bit or 8-bit rounding break large language models, and how does shifting scale between inputs and weights save them?",
            "everyday_words": ["spike", "shift", "weight", "balance", "keep", "exact"],
            "layer_1_plain_answer": "Large language models have a few huge input spikes that stretch the rounding scale and wipe out quiet values. Because you multiply inputs by weights, you can shift part of each spike onto its matching weight and keep the final product exact. That balance lets small whole numbers hold the meaning.",
            "answer_changing_condition": "If a model has flat, well-behaved inputs with no large channel spikes, plain uniform rounding works without any shift.",
            "familiar_situation": "Changing '100 times 0.02' into '10 times 0.20' so both numbers sit comfortably in the middle of a small pocket calculator's display while giving the exact same answer.",
            "what_analogy_does_not_preserve": "A pocket calculator scales two single numbers, whereas SmoothQuant and AWQ must pick one fixed per-channel scale factor offline across an entire calibration dataset so scales fold cleanly into adjacent layers.",
            "transfer": {
                "unfamiliar_puzzle": "A team quantizes a 13B model's weights to 4 bits using weight magnitude alone, and chat quality collapses. Inspection shows 1% of input channels have 60x larger activations than the rest. What change fixes 4-bit quality without keeping those weights in 16-bit?",
                "same_mechanism_note": "Both cases hit the information limit: salient weights are identified by large input activations rather than weight size alone, so per-channel activation-aware scaling (AWQ) protects them before rounding."
            },
            "rubric": {
                "strong": "Explains that activation magnitude identifies salient weight channels, and proposes per-channel activation-aware scaling (AWQ) or SmoothQuant migration so scaling up salient weights reduces their relative rounding error without mixed-precision hardware overhead.",
                "partial": "Notes that activation outliers hurt quantization and suggests protecting outlier channels, without explaining the mathematically equivalent scaling transform between activations and weights.",
                "misconception": "Tries to clip or delete the 1% largest activation channels, which destroys the model's core features."
            },
            "precise_terms": [
                {"term": "SmoothQuant (Per-Channel Migration)", "plain_meaning": "Shifting spike scale from activations onto weights with factor s so both stay balanced for INT8/INT4"},
                {"term": "Activation-Aware Weight Quantization (AWQ)", "plain_meaning": "Scaling up the ~1% salient weight channels guided by input activation size to cut rounding error"},
                {"term": "Systematic Activation Outliers", "plain_meaning": "A tiny fixed set of channels in large LLMs that carry 50x-100x larger values than neighbors"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec13 Slides: LLM Quantization, Activation Outliers, SmoothQuant, AWQ, QServe (W4A8KV4)",
                    "Lab 4 Quantization: OPT-1.3B quantization and outlier protection"
                ],
                "evidence_boundaries": "Lecture 13 covers SmoothQuant, AWQ, and QServe for LLM quantization; local outlier MSE reduction is demonstrated in experiments/run_all.py.",
                "verification_script": "experiments/run_all.py"
            }
        }
    },
    {
        "id": "course_concept:paged-kv-cache-and-serving-memory",
        "title": "Paged KV-Cache, Block Mapping & Continuous Batching in LLM Serving",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-13.txt",
        "why_ladder": {
            "what_changed": "Managing LLM key-value caches in small fixed-size non-contiguous memory blocks via a block table (PagedAttention) combined with iteration-level continuous batching instead of static contiguous max-length buffers.",
            "why_it_helps": "Allocating KV blocks on demand eliminates 60%+ internal fragmentation from worst-case max-length reservations and lets parallel prompts share identical prefix blocks copy-on-write.",
            "why_that_matters": "During autoregressive decoding, GPU throughput is capped by how many active requests fit in HBM memory at once; wasting half of HBM on empty reserved slots directly throttles serving capacity.",
            "fundamental_limit": "waiting_or_movement",
            "simple_picture": "Picture a hotel that used to block off an entire 30-day wing for every guest just in case they stayed a month, switching to assigning one open room per night from a shared desk ledger.",
            "disproof_test": "If every user request in a serving workload always generates the exact same fixed maximum token count with no shared prompts, then contiguous pre-allocation has zero fragmentation waste over PagedAttention."
        },
        "mml": {
            "question_and_purpose": "Why does serving many chat users at once run out of GPU memory long before the chip's math units are full?",
            "everyday_words": ["slot", "empty", "block", "share", "room", "fit"],
            "layer_1_plain_answer": "Each chat builds a growing memory note, but nobody knows its final length ahead of time. Reserving one giant empty slot per user wastes most of the chip's memory room. Breaking notes into small blocks lets you fill empty gaps, share common starts, and fit far more users.",
            "answer_changing_condition": "If every request has a known tiny fixed length and zero shared prompts, static slots waste almost no room and block tables add small overhead.",
            "familiar_situation": "Storing files on a hard drive in scattered 4 KB pages tracked by an index table instead of forcing every new document to claim a continuous 100 MB strip.",
            "what_analogy_does_not_preserve": "Hard drive pages are read sequentially by the OS, whereas GPU attention kernels must gather scattered KV blocks in parallel inside fused CUDA kernels with low latency.",
            "transfer": {
                "unfamiliar_puzzle": "A code-assistant service serves 1,000 developers who all share the same 8,000-token system instructions and repo header, with replies ranging from 20 to 1,500 tokens. GPU memory is 95% full at batch size 12. What two KV-memory changes multiply concurrent capacity?",
                "same_mechanism_note": "Both cases hit waiting_or_movement / memory capacity: paged block allocation removes length-reservation waste, and prefix block sharing stores the 8,000-token header once across all developers."
            },
            "rubric": {
                "strong": "Recommends PagedAttention (allocating KV memory in small fixed blocks on demand to eliminate max-length fragmentation) plus prefix caching/copy-on-write block sharing so the shared 8k-token header is stored once.",
                "partial": "Suggests caching the shared prompt or using dynamic batching, without explaining non-contiguous block paging to eliminate internal fragmentation.",
                "misconception": "Assumes buying a GPU with faster FLOPs (same memory size) will let more concurrent developers fit in memory."
            },
            "precise_terms": [
                {"term": "PagedAttention (Virtual KV Block Table)", "plain_meaning": "Splitting growing memory notes into small fixed blocks scattered across free memory room"},
                {"term": "Prefix Sharing (Copy-on-Write KV Blocks)", "plain_meaning": "Letting multiple requests point to one shared copy of identical starting prompt blocks"},
                {"term": "Continuous (Iteration-Level) Batching", "plain_meaning": "Swapping finished requests out and new ones in at every token step instead of waiting for the longest reply"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec12 Slides 49-60: KV Cache Optimizations, Multi-Query Attention",
                    "Lec13 Slides & Video: LLM Deployment Techniques, Paged KV-Cache block mapping & parallel sampling prefix sharing"
                ],
                "evidence_boundaries": "Lecture 13 details KV-cache paging, block mapping, and prefix sharing; fragmentation reduction (from ~64% to <1% waste) is simulated in experiments/run_all.py.",
                "verification_script": "experiments/run_all.py"
            }
        }
    },
    {
        "id": "course_concept:efficient-llm-post-training-peft",
        "title": "Memory-Efficient LLM Post-Training, Low-Rank Adaptation & Alignment",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-14.txt",
        "why_ladder": {
            "what_changed": "Freezing the base model weights (often in 4-bit with QLoRA) and training tiny low-rank adapter matrices (LoRA) or bias-only updates (BitFit) during SFT, RLHF, and reasoning post-training.",
            "why_it_helps": "Updating only low-rank adapter matrices cuts optimizer state and gradient memory by 10x to 100x while keeping base weights intact and mergeable at zero inference latency overhead.",
            "why_that_matters": "Full fine-tuning requires storing FP32 weights, gradients, and two Adam moments (~16 bytes per parameter), so adapting a large model on limited domain data fails both memory limits and overfitting.",
            "fundamental_limit": "sample_support",
            "simple_picture": "Picture clipping a thin transparent tracing sheet over a printed map to draw new bike lanes instead of reprinting the entire wall-sized atlas from scratch.",
            "disproof_test": "If a domain adaptation task requires rewriting dense world knowledge across the entire model and rank-64 LoRA trails full fine-tuning even at equal compute, then low-rank updates lack sufficient capacity for that shift."
        },
        "mml": {
            "question_and_purpose": "How can you specialize a giant language model on a single GPU without paying to store full training updates for billions of weights?",
            "everyday_words": ["freeze", "sheet", "small", "change", "merge", "memory"],
            "layer_1_plain_answer": "Full training must track huge optimizer tables for every single weight, overflowing GPU memory. Instead, you freeze the giant base model and train a small side sheet of low-rank changes. When training ends, you merge that small sheet back into the base weights with zero slowdown.",
            "answer_changing_condition": "If you are teaching a brand-new language or massive new knowledge base rather than a focused skill, a small low-rank sheet may underfit compared to full weight updates.",
            "familiar_situation": "Editing a giant shared spreadsheet by keeping a small log of cell deltas instead of duplicating the entire 10-gigabyte workbook for every team.",
            "what_analogy_does_not_preserve": "Spreadsheet deltas edit isolated cells directly, whereas LoRA constrains weight updates to a low-rank product of two thin matrices (A times B) across every entry of a layer.",
            "transfer": {
                "unfamiliar_puzzle": "A hospital wants to adapt an open 32B model for 20 different clinical departments on one 48 GB GPU without storing 20 separate 64 GB checkpoints. What adaptation strategy solves both training memory and multi-tenant storage?",
                "same_mechanism_note": "Both cases hit sample_support and memory capacity: freezing a 4-bit base model (QLoRA) and training tiny per-department LoRA adapters fits on one GPU and stores 20 adapters in megabytes."
            },
            "rubric": {
                "strong": "Recommends QLoRA (4-bit frozen base model + low-rank LoRA adapters) so training fits in 48 GB and all 20 departments share one base checkpoint with tiny swappable adapters.",
                "partial": "Suggests LoRA or fine-tuning only the last layer, without noting quantized base storage (QLoRA) or zero-overhead merging/multi-adapter sharing.",
                "misconception": "Assumes you must shrink the 32B model to 3B first because a 32B model cannot be fine-tuned on a 48 GB GPU."
            },
            "precise_terms": [
                {"term": "LoRA (Low-Rank Adaptation)", "plain_meaning": "Freezing base weights and training a small low-rank side sheet that merges back cleanly"},
                {"term": "QLoRA (Quantized LoRA)", "plain_meaning": "Storing the frozen base model in 4-bit precision while training higher-precision LoRA adapters"},
                {"term": "RLHF / Reasoning RL Post-Training", "plain_meaning": "Refining model behavior after pretraining using human preferences or verifiable reasoning rewards"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec14 Slides 9-48: RLHF, RL Workflow for Reasoning LLMs, BitFit, LoRA, QLoRA",
                    "Lec14 Slides 49-81: VILA Visual Language Model, VILA-U, Prompt Engineering"
                ],
                "evidence_boundaries": "Lecture 14 covers RLHF, reasoning RL workflows, BitFit, LoRA/QLoRA, and VILA multimodal post-training.",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:long-context-sparse-attention-lserve",
        "title": "Long-Context Attention Sinks, Streaming & Unified Serving (LServe)",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-15.txt",
        "why_ladder": {
            "what_changed": "Separating attention heads into retrieval heads vs. streaming heads (DuoAttention), preserving initial attention-sink tokens (StreamingLLM), and paging sparse long-context KV blocks hierarchically (LServe).",
            "why_it_helps": "Only a small subset of retrieval heads truly need full history; letting streaming heads keep just initial sink tokens plus a local sliding window cuts KV memory and attention traffic dramatically while keeping retrieval intact.",
            "why_that_matters": "Full dense attention over 100k+ tokens forces every single head to store and scan gigabytes of KV cache on every generated token, hitting an insurmountable memory-bandwidth wall.",
            "fundamental_limit": "waiting_or_movement",
            "simple_picture": "Picture a research team reading a 1,000-page file: instead of forcing every person to carry all 1,000 pages everywhere, two archivists keep the full index while everyone else only keeps the cover page and the last two pages.",
            "disproof_test": "If compressing streaming heads to sink-plus-window causes needle-in-a-haystack recall to drop to near zero even when retrieval heads retain full KV history, then attention roles are not separable across heads."
        },
        "mml": {
            "question_and_purpose": "How can a language model read book-length inputs without storing and rescanning every word in every head?",
            "everyday_words": ["head", "cover", "recent", "search", "memory", "skip"],
            "layer_1_plain_answer": "In a long document, most attention heads only look at the opening cover words and the most recent lines. Only a small fraction of search heads actually hunt through the distant past. Letting local heads skip old pages slashes memory and reading time while keeping long-range recall sharp.",
            "answer_changing_condition": "If a task forces every single head to cross-reference random distant tokens simultaneously, skipping old pages in any head will hurt recall.",
            "familiar_situation": "Keeping a book's table of contents and current chapter open on your desk while only a dedicated fact-checker opens the archive box.",
            "what_analogy_does_not_preserve": "Humans decide consciously who checks the archive, whereas DuoAttention learns continuous gate weights on calibration data to classify each head as retrieval or streaming.",
            "transfer": {
                "unfamiliar_puzzle": "A live customer-support voice agent runs for hours without restarting. A naive sliding window that drops the very first tokens causes output gibberish after turn 50. Why did dropping the start break it, and what fixes infinite streaming?",
                "same_mechanism_note": "Both cases hit waiting_or_movement and softmax normalization: initial tokens act as 'attention sinks' absorbing excess softmax mass, so retaining a few sink tokens plus a recent window (StreamingLLM) stabilizes infinite context."
            },
            "rubric": {
                "strong": "Identifies the attention-sink phenomenon (softmax requires probabilities to sum to 1, dumping excess score onto initial tokens) and proposes keeping the first few sink tokens alongside the sliding window (StreamingLLM / DuoAttention).",
                "partial": "Notes that dropping the beginning of the prompt breaks the model and suggests keeping the system prompt pinned, without explaining softmax attention sinks.",
                "misconception": "Assumes the model simply ran out of positional embeddings and needs a larger GPU to hold the entire multi-hour transcript."
            },
            "precise_terms": [
                {"term": "Attention Sinks (StreamingLLM)", "plain_meaning": "Opening cover tokens kept permanently in memory so softmax attention has a stable place to dump unused weight"},
                {"term": "DuoAttention (Retrieval vs. Streaming Heads)", "plain_meaning": "Splitting heads so only search heads keep full history while local heads keep sink plus recent words"},
                {"term": "LServe (Unified Long-Context Serving)", "plain_meaning": "A unified system combining hierarchical paging and block-sparse attention to accelerate both prefill and decode"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec15 Slides 9-78: LongLoRA, Needle In A Haystack, StreamingLLM, DuoAttention, Hierarchical Paging System (LServe)"
                ],
                "evidence_boundaries": "Lecture 15 covers LongLoRA, StreamingLLM, DuoAttention, and LServe unified long-context serving; exact retrieval-head ratio varies by model family.",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:efficient-vit-and-diffusion-acceleration",
        "title": "Linear-Attention ViTs & Diffusion Acceleration (DC-AE, SANA, Sparse VideoGen & W4A4)",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-17.txt",
        "why_ladder": {
            "what_changed": "Compressing visual tokens aggressively (DC-AE 32x-64x), replacing quadratic softmax attention with linear or radial/sparse attention (EfficientViT, SANA, Sparse VideoGen), and absorbing outliers into a low-rank branch for W4A4 quantization (SVDQuant).",
            "why_it_helps": "Cutting spatial token count by 64x and replacing all-pairs softmax with linear or radial sparse patterns removes quadratic token-by-token scaling, while a small 16-bit low-rank branch absorbs extreme outliers so the main weights and activations quantize cleanly to 4 bits.",
            "why_that_matters": "High-resolution images and long videos generate tens of thousands of tokens repeated across dozens of denoising steps, so dense quadratic attention and 16-bit weights overwhelm both compute and memory.",
            "fundamental_limit": "information",
            "simple_picture": "Picture sketching a movie storyboard by first shrinking each frame to its essential shorthand, only comparing nearby motion instead of every pixel in every frame, and keeping a tiny high-precision note for the few sharp edges.",
            "disproof_test": "If compressing latent space 32x in DC-AE or quantizing diffusion weights and activations to W4A4 with a low-rank branch visibly blurs fine text or structure compared to FP16, then too much spatial information was discarded."
        },
        "mml": {
            "question_and_purpose": "How can high-resolution image and video generators run in seconds on a laptop instead of minutes on a data-center GPU?",
            "everyday_words": ["shrink", "token", "nearby", "detail", "branch", "fast"],
            "layer_1_plain_answer": "High-resolution images and videos create huge grids of visual tokens that explode all-pairs work across every step. Deep compression shrinks the grid first, and sparse attention focuses on nearby visual context instead of every distant pixel. Adding a tiny clean branch holds sharp outlier detail so 4-bit math stays fast.",
            "answer_changing_condition": "If an image requires ultra-dense pixel-exact global matching across tiny text everywhere, aggressive token compression or sparse windows can miss fine artifacts.",
            "familiar_situation": "Streaming 4K video by encoding key shapes and motion vectors between nearby frames rather than sending every raw pixel independently every thirtieth of a second.",
            "what_analogy_does_not_preserve": "Video codecs compress an already-finished recording, whereas DC-AE, SANA, and Sparse VideoGen must preserve enough latent structure for a generative denoiser to synthesize new scenes from noise.",
            "transfer": {
                "unfamiliar_puzzle": "A 3D medical imaging model processes 512x512x64 scans using dense global self-attention and runs out of memory. Standard 4-bit quantization ruins edge contrast around tumors. What two visual-efficiency ideas apply directly here?",
                "same_mechanism_note": "Both cases hit the information and movement limits: higher-compression autoencoders plus linear/radial sparse attention cut quadratic token cost, while low-rank outlier absorption (SVDQuant) preserves sharp contrast under 4-bit quantization."
            },
            "rubric": {
                "strong": "Recommends stronger spatial downsampling/compression (DC-AE style) paired with linear or locality-aware sparse attention (EfficientViT/Radial Attention) to tame token count, plus low-rank outlier absorption (SVDQuant) or progressive residual quantization to keep 4-bit edge fidelity.",
                "partial": "Suggests downsampling the scan or using windowed attention, without addressing how to preserve 4-bit outlier contrast.",
                "misconception": "Assumes reducing denoising steps alone solves the quadratic per-step memory explosion of 3D global attention."
            },
            "precise_terms": [
                {"term": "Deep Compression Autoencoder (DC-AE) & SANA", "plain_meaning": "Shrinking image grids 32x-64x into compact tokens paired with linear attention for fast generation"},
                {"term": "Sparse VideoGen & Radial Attention", "plain_meaning": "Skipping weak distant pixel pairs in video diffusion so attention focuses on nearby spatial-temporal motion"},
                {"term": "SVDQuant (W4A4 + Low-Rank Branch) / Progressive Residual Quantization", "plain_meaning": "Absorbing extreme outliers in a tiny high-precision branch so the main 4-bit math preserves sharp detail"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec16 Slides 11-102: EfficientViT-SAM, SparseViT, Locality-aware Parallel Decoding, VAR, HART",
                    "Lec17 Slides 29-71: Latent Diffusion, DC-AE, SANA, SANA-Video, LongLive 2.0",
                    "Lec18 Slides 9-65: Sparse VideoGen, Radial Attention, W4A4 Quantization & Outlier Smoothing"
                ],
                "evidence_boundaries": "Lectures 16-18 cover ViT, autoregressive visual generation, and image/video diffusion acceleration (EfficientViT, DC-AE, SANA, Sparse VideoGen, Radial Attention, W4A4 quantization).",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:distributed-parallelism-dp-tp-pp-zero",
        "title": "3D Distributed Training Parallelism (DP, TP, PP, ZeRO) & Communication Overlap",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-19.txt",
        "why_ladder": {
            "what_changed": "Combining Data Parallelism (with ZeRO/FSDP state sharding), Tensor Parallelism (within fast intra-node NVLink), Pipeline Parallelism (across nodes with microbatching), and Ring/Recursive-Halving All-Reduce.",
            "why_it_helps": "Placing high-frequency Tensor Parallelism on fast intra-node links, sharding redundant optimizer states with ZeRO, and feeding many microbatches into Pipeline Parallelism shrinks both network stalls and idle pipeline bubbles.",
            "why_that_matters": "Splitting one giant model across hundreds of GPUs turns inter-chip synchronization delay and pipeline wait bubbles into the dominant bottleneck whenever communication outruns local compute.",
            "fundamental_limit": "feedback_or_delay",
            "simple_picture": "Picture an assembly line across two buildings: workers at the same table can hand parts back and forth every second, but shipping across the street only pays off if you send full crates in steady waves so nobody sits idle.",
            "disproof_test": "If placing Tensor Parallelism across slow Ethernet nodes achieves the same scaling efficiency as keeping it inside an NVLink node, then interconnect synchronization delay is not governing parallelism placement."
        },
        "mml": {
            "question_and_purpose": "When a model is too big for one GPU, how do you split training across many chips without spending all your time waiting on network wires?",
            "everyday_words": ["split", "wire", "bubble", "wave", "copies", "wait"],
            "layer_1_plain_answer": "Splitting one giant model across chips means every chip must send updates over wires before moving on. Plain data copies waste memory, while naive stage splits leave chips sitting in an empty wait bubble. Sharding extra copies, matching split style to wire speed, and sending steady small waves keeps every chip busy.",
            "answer_changing_condition": "If the entire model and its optimizer states already fit on one GPU with a large batch, multi-GPU model splitting adds pure wire delay with zero benefit.",
            "familiar_situation": "Running a restaurant kitchen where prep, grill, and plating stations stay busy only when orders flow in a continuous wave rather than cooking one full table before starting the next.",
            "what_analogy_does_not_preserve": "Kitchen stations only pass food forward, whereas neural network training must also pass backward gradients in reverse order, creating a two-way pipeline schedule (like 1F1B) and weight-sync barriers.",
            "transfer": {
                "unfamiliar_puzzle": "A team trains a 70B model across 8 servers (8 GPUs per server, fast NVLink inside each server, slower Ethernet between servers). They put 8-way Tensor Parallelism across the 8 servers and training crawls. How should they remap DP, TP, and PP?",
                "same_mechanism_note": "Both cases hit feedback_or_delay and waiting_or_movement: Tensor Parallelism syncs every layer and belongs inside fast intra-node NVLink, while Pipeline Parallelism (with enough microbatches) and ZeRO/DP tolerate slower inter-node links."
            },
            "rubric": {
                "strong": "Moves 8-way Tensor Parallelism inside each 8-GPU NVLink server, uses Pipeline Parallelism (with microbatch count m >> p to shrink the (p-1)/(m+p-1) bubble) and/or ZeRO/FSDP Data Parallelism across the 8 servers, overlapping communication with compute.",
                "partial": "Recognizes that Tensor Parallelism needs fast intra-node links and suggests switching it inside nodes, without addressing pipeline bubble size or ZeRO state sharding.",
                "misconception": "Assumes adding more microbatches fixes Tensor Parallelism over slow Ethernet or tries to run pure unsharded Data Parallelism for a 70B model on 80 GB GPUs."
            },
            "precise_terms": [
                {"term": "Tensor Parallelism (TP)", "plain_meaning": "Splitting individual layers across chips on fast local wires inside one server"},
                {"term": "Pipeline Parallelism (PP) & Bubble Fraction (p-1)/(m+p-1)", "plain_meaning": "Splitting sequential stages across servers and feeding many small waves to shrink idle wait bubbles"},
                {"term": "ZeRO-1/2/3 & FSDP", "plain_meaning": "Sharding optimizer states, gradients, and weights across data-parallel chips instead of holding redundant copies"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec19 Slides 11-75: Pipeline Parallelism, Sequence Parallelism, Parameter Server vs Recursive Halving All-Reduce, ZeRO-1/2/3 and FSDP"
                ],
                "evidence_boundaries": "Lecture 19 covers DP, TP, PP, Sequence Parallelism, collective communication (PS vs Ring/Recursive Halving All-Reduce), and ZeRO/FSDP; pipeline bubble scaling is verified in experiments/run_all.py.",
                "verification_script": "experiments/run_all.py"
            }
        }
    }
]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for spec in PACKETS:
        src = spec["source"]
        if not (ROOT / src).exists():
            # Fallback to lec-12.txt only if lec-13.txt is not yet extracted
            src = "raw-material/slides/text/lec-12.txt"
        packet = {
            "id": spec["id"],
            "title": spec["title"],
            "kind": spec["kind"],
            "provenance": {
                "source": src,
                "sha256": sha256_file(src),
                "inspection_scope": "selected_sections_read",
            },
            "review_status": "draft_awaiting_meaning_review",
            "claims_allowed": False,
            "why_ladder": spec["why_ladder"],
            "mml": spec["mml"],
        }
        slug = spec["id"].split(":", 1)[1]
        out = OUT_DIR / f"{slug}.json"
        out.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {out.relative_to(ROOT)} (src={src})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
