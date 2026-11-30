#!/usr/bin/env python3
"""Write and validate Batch 1 (Lectures 1-8) MIT 6.5940 Why-Ladder + MML packets."""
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
        "id": "course_concept:roofline-arithmetic-intensity-wall",
        "title": "Roofline Arithmetic Intensity & Memory-Bandwidth Walls",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-02.txt",
        "why_ladder": {
            "what_changed": "Evaluating neural network layers by arithmetic intensity (operations per byte moved) on a roofline curve instead of counting FLOPs or parameter count alone.",
            "why_it_helps": "Comparing a layer's operations-per-byte ratio against the chip's ridge point reveals whether execution time is capped by memory transfer speed or by math unit throughput.",
            "why_that_matters": "Moving one number from off-chip DRAM costs orders of magnitude more time and energy than multiplying it, so low-reuse layers leave compute cores sitting idle waiting on memory wires.",
            "fundamental_limit": "waiting_or_movement",
            "simple_picture": "Picture a fast chef who can chop ten vegetables per second, standing idle because a single narrow hallway only lets one helper walk one carrot from the pantry every second.",
            "disproof_test": "If cutting off-chip memory bandwidth in half leaves single-token decode latency unchanged while math units stay busy, then data movement is not the limiting wall."
        },
        "mml": {
            "question_and_purpose": "Why can a model with fewer math steps still run slower on a fast chip than a heavier model?",
            "everyday_words": ["math", "carried", "wait", "reuse", "hallway", "speed"],
            "layer_1_plain_answer": "Every number must be carried from slow storage before the chip can do math on it. If the chip does only one quick math step per number carried, the workers wait by the hallway most of the time. Real speed rises only when each carried number gets reused across many math steps.",
            "answer_changing_condition": "If a layer reuses each loaded number enough times to cross the chip's balance point, hallway waiting stops and raw math speed becomes the true ceiling.",
            "familiar_situation": "Washing one dish at a time by walking to the pantry for a drop of soap per plate, versus bringing the whole soap bottle once to wash a full stack of plates.",
            "what_analogy_does_not_preserve": "In a kitchen you only carry soap once, whereas on a GPU you can overlap some data fetching with math using small fast on-chip buffers and batching across many inputs.",
            "transfer": {
                "unfamiliar_puzzle": "A team replaces a standard 3x3 layer with a smaller layer that has half the math count, yet phone inference latency gets worse. Explain why cutting math did not cut wall-clock time.",
                "same_mechanism_note": "Both cases are governed by waiting_or_movement: when operations per byte drop below the hardware ridge point, memory transfer time dominates total latency."
            },
            "rubric": {
                "strong": "Identifies that the smaller layer has lower arithmetic intensity (fewer ops per byte fetched), pushing execution into the memory-bandwidth-bound region of the roofline so cores wait on data movement.",
                "partial": "Notes that FLOPs do not equal latency or mentions memory overhead, without linking operations-per-byte reuse to the chip's bandwidth vs compute ceiling.",
                "misconception": "Assumes fewer math operations always guarantee lower latency and blames compiler bugs or noisy timers instead of memory traffic."
            },
            "precise_terms": [
                {"term": "Arithmetic Intensity (FLOPs/Byte)", "plain_meaning": "How many math steps the chip finishes for each byte carried from memory"},
                {"term": "Roofline Ridge Point", "plain_meaning": "The reuse threshold where hallway waiting ends and raw math speed takes over"},
                {"term": "Memory-Bandwidth Bound", "plain_meaning": "The regime where fast math cores sit idle waiting for numbers to arrive from storage"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec02 Slides 50-78: Latency vs. Throughput, #Parameters, MACs/FLOPs, Efficiency of Neural Networks",
                    "Lab 1 GPU Basics: Roofline model and prefill vs decode arithmetic intensity"
                ],
                "evidence_boundaries": "Slides establish why #Parameters and MACs alone mispredict latency and introduce latency/throughput and hardware efficiency metrics; exact H100 numbers are verified locally in experiments/run_all.py.",
                "verification_script": "experiments/run_all.py"
            }
        }
    },
    {
        "id": "course_concept:gpu-profiling-cuda-graphs-flashattention",
        "title": "GPU Profiling, Kernel Launch Overhead & IO-Aware FlashAttention",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-02.txt",
        "why_ladder": {
            "what_changed": "Recording GPU timelines to capture launch gaps with CUDA Graphs and tiling attention blocks inside fast on-chip SRAM (FlashAttention) instead of materializing full score tables in off-chip HBM.",
            "why_it_helps": "Capturing static sequences in one CUDA Graph removes repeated CPU-to-GPU launch stalls, while SRAM tiling computes exact attention in one fused pass without writing and rereading giant intermediate tables from slow HBM.",
            "why_that_matters": "Repeatedly dispatching tiny kernels or shipping quadratic intermediate tables across off-chip memory wastes time on control and memory movement rather than useful arithmetic.",
            "fundamental_limit": "waiting_or_movement",
            "simple_picture": "Picture a workshop where workers pause after every nail waiting for the boss to shout the next step, and carry half-built chairs back to the distant warehouse between every single screw.",
            "disproof_test": "If fusing attention into on-chip SRAM tiles or replaying a CUDA Graph does not shrink idle timeline gaps or off-chip HBM bytes transferred on a profiler trace, then launch overhead and intermediate HBM traffic were not the bottleneck."
        },
        "mml": {
            "question_and_purpose": "Why can two programs that do the exact same math finish at wildly different speeds on the same chip?",
            "everyday_words": ["step", "trip", "desk", "warehouse", "pause", "bundle"],
            "layer_1_plain_answer": "Doing the same math takes much longer if the chip pauses between every tiny step and makes extra trips to a distant warehouse. Keeping small chunks on a fast local desk lets the chip finish each bundle before writing back. Cutting pauses and warehouse trips speeds up the exact same math.",
            "answer_changing_condition": "If each step is already huge enough to hide launch pauses and its scratch work fits on the fast desk, bundling and tiling add little extra gain.",
            "familiar_situation": "Packing groceries by grabbing one item at a time from the checkout belt and walking to the car, versus loading a full basket at the counter and making one trip.",
            "what_analogy_does_not_preserve": "A checkout basket can hold any mix of shapes, whereas on-chip GPU SRAM has a strict fixed kilobyte size that constrains tile dimensions and requires online rescaling of running sums.",
            "transfer": {
                "unfamiliar_puzzle": "A developer splits a 5-step image filter into five separate GPU calls that each write a full-resolution image back to main memory. Profiling shows the GPU is busy only 35% of the time. What two changes recover the lost speed?",
                "same_mechanism_note": "Both cases hit waiting_or_movement: separate kernels pay repeated off-chip memory round-trips and host launch gaps that fusion and graph capture eliminate."
            },
            "rubric": {
                "strong": "Recommends fusing the five elementwise steps into one tiled kernel so intermediate pixels stay in fast on-chip registers/SRAM, and capturing static launch sequences to remove host-side dispatch gaps.",
                "partial": "Suggests fusing kernels to save memory reads or batching more images, without explaining the role of on-chip SRAM vs off-chip HBM or launch gaps.",
                "misconception": "Tries to shrink the floating-point precision of the filter math first while keeping five separate memory round-trips untouched."
            },
            "precise_terms": [
                {"term": "IO-Aware Tiling (FlashAttention)", "plain_meaning": "Keeping small blocks of data on the fast local desk to avoid warehouse trips"},
                {"term": "CUDA Graph Capture", "plain_meaning": "Bundling a fixed list of small chip steps into one replayable command to remove pauses"},
                {"term": "Kernel Fusion", "plain_meaning": "Combining back-to-back math steps so intermediate results never leave fast local storage"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec02 Slides 50-78: Efficiency of Neural Networks, Latency vs. Throughput",
                    "Lab 1 GPU Basics: Chrome trace profiling, CUDA Graphs, and FlashAttention"
                ],
                "evidence_boundaries": "Lec02 introduces layer-level efficiency and latency vs throughput; Lab 1 concretizes profiling timelines, CUDA Graph replay, and FlashAttention IO-awareness.",
                "verification_script": "experiments/run_all.py"
            }
        }
    },
    {
        "id": "course_concept:structured-nm-pruning-sparse-hardware",
        "title": "Unstructured vs. Structured N:M Pruning & Sparse Hardware PEs",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-04.txt",
        "why_ladder": {
            "what_changed": "Shifting from fine-grained unstructured pruning (dropping arbitrary individual weights) to structured channel pruning and hardware-aligned N:M (2:4) sparsity paired with compressed sparse hardware units.",
            "why_it_helps": "Enforcing a fixed pattern like two non-zero weights in every group of four lets tensor cores pack values with tiny 2-bit masks and stream dense contiguous rows without pointer chasing.",
            "why_that_matters": "Randomly scattered zeros force hardware to store heavy index pointers and make irregular memory fetches, so 50% unstructured pruning often runs slower than a dense matrix multiply.",
            "fundamental_limit": "waiting_or_movement",
            "simple_picture": "Picture a bus with half its seats empty at random versus dropping every second bus completely: random empty seats still force the driver to drive the whole heavy bus down the road.",
            "disproof_test": "If a standard GPU executes a 50% randomly pruned matrix faster than a 2:4 structured matrix of the same size without custom sparse hardware, then irregular memory indexing is not the limiting penalty."
        },
        "mml": {
            "question_and_purpose": "Why can deleting half the weights in a neural network fail to make it run any faster on a GPU?",
            "everyday_words": ["zero", "pattern", "skip", "map", "row", "fast"],
            "layer_1_plain_answer": "Deleting weights at random leaves zeros scattered all over the table. To skip those zeros, the chip must read a bulky map of where each real number hides, breaking fast row reads. Keeping a neat repeating pattern lets the chip skip zeros cleanly and stay fast.",
            "answer_changing_condition": "If you build custom sparse hardware that decodes compressed columns directly, or reach extreme sparsity above 90%, unstructured skipping can recover real speed.",
            "familiar_situation": "Reading a book where random words are whited out versus tearing out whole unnecessary chapters: skipping random blank spots barely saves page-turning time.",
            "what_analogy_does_not_preserve": "Human eyes skip blank words effortlessly, whereas SIMD GPU warps execute in lockstep and stall an entire lane group if even one thread still has a non-zero weight.",
            "transfer": {
                "unfamiliar_puzzle": "An edge team prunes 60% of individual weights in a speech model and confirms accuracy holds, yet mobile inference speed drops by 8%. What pruning change fixes the wall-clock time?",
                "same_mechanism_note": "Both cases hit waiting_or_movement: irregular sparsity destroys contiguous memory coalescing and adds index metadata unless constrained to structured channels or N:M blocks."
            },
            "rubric": {
                "strong": "Explains that irregular 60% sparsity adds index lookup overhead and breaks SIMD vectorization; recommends structured channel/filter pruning or hardware-supported 2:4 N:M sparsity.",
                "partial": "Notes that unstructured pruning is hard for hardware to accelerate, without specifying structured channel or N:M patterns or the index/coalescing cause.",
                "misconception": "Recommends pruning even more random weights to 70% assuming the speedup will automatically appear once fewer multiplications remain."
            },
            "precise_terms": [
                {"term": "N:M Structured Sparsity (2:4)", "plain_meaning": "A neat repeating pattern keeping at most N non-zero numbers in every block of M"},
                {"term": "Channel / Coarse-Grained Pruning", "plain_meaning": "Removing whole rows or columns so the remaining table stays completely dense"},
                {"term": "Compressed Sparse Column (CSC) Index Overhead", "plain_meaning": "The bulky pointer map needed to locate scattered non-zero weights"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec03 Slides 26-46: Pruning at Different Granularities (fine-grained, pattern, vector, kernel, channel)",
                    "Lec04 Slides 64-109: System & Hardware Support for Sparsity, EIE, sparse MMA, weight-stationary execution"
                ],
                "evidence_boundaries": "Lectures 3 and 4 cover pruning granularities, sensitivity analysis (AMC/NetAdapt), and hardware sparsity engines (EIE, 2:4 MMA, TorchSparse); local speedup trade-off is modeled in experiments/run_all.py.",
                "verification_script": "experiments/run_all.py"
            }
        }
    },
    {
        "id": "course_concept:linear-quantization-granularity-qat",
        "title": "Linear Quantization Granularity, Dynamic Range & QAT",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-06.txt",
        "why_ladder": {
            "what_changed": "Mapping continuous FP32 weights and activations onto low-bit integers (`r = S(q - Z)`) with per-channel or per-group scaling, calibrated clipping ranges, and quantization-aware training via straight-through estimators.",
            "why_it_helps": "Assigning a separate scale factor to each channel or small group prevents one extreme outlier from stretching the rounding step size across the entire tensor, while fake quantization during training lets weights adapt around rounding noise.",
            "why_that_matters": "Every lost bit cuts the number of representable levels in half, so a single oversized range wastes nearly all integer buckets and destroys signal information unless range and granularity match the data.",
            "fundamental_limit": "information",
            "simple_picture": "Picture measuring both an ant and a skyscraper with one ruler that only has sixteen tick marks: if you use one shared ruler, the ant rounds to zero, whereas giving each its own ruler preserves both.",
            "disproof_test": "If per-tensor 4-bit quantization preserves the exact same output error as per-group 4-bit quantization on layers containing 50x channel outliers, then dynamic-range stretching is not the cause of accuracy collapse."
        },
        "mml": {
            "question_and_purpose": "How can shrinking 32-bit decimal weights down to 4-bit or 8-bit whole numbers keep a model's answers intact?",
            "everyday_words": ["ruler", "tick", "round", "group", "outlier", "fit"],
            "layer_1_plain_answer": "Quantizing replaces fine decimals with a small ruler that has only a few evenly spaced ticks. One huge outlier stretches the ruler so small numbers round to zero and lose their meaning. Giving each small group its own fitted ruler keeps enough ticks where the numbers actually live.",
            "answer_changing_condition": "If all numbers in a layer already fall in a tight, flat band with no outliers, one shared ruler fits just as well as many group rulers.",
            "familiar_situation": "Storing both daily temperature in degrees and a person's height in inches using a 16-level scale: giving each measurement its own min-max range keeps useful detail.",
            "what_analogy_does_not_preserve": "Separate rulers for unrelated measurements never get multiplied together, whereas quantized neural network layers must rescale integer dot products back into matching units inside fused integer kernels.",
            "transfer": {
                "unfamiliar_puzzle": "A sensor team compresses audio filter weights to 4 bits using one global max value across all 128 frequency bands, and quiet bands turn to silence. What quantization change restores the quiet bands without adding more bits per weight?",
                "same_mechanism_note": "Both cases hit the information limit: a global scale wastes quantization levels on empty range caused by loud bands, whereas per-band (per-channel) scaling restores resolution."
            },
            "rubric": {
                "strong": "Recommends switching from per-tensor to per-channel or per-group scaling (and optionally clipping extreme outliers via MSE/KL calibration) so each band gets its own tight quantization range.",
                "partial": "Identifies that loud bands are distorting the scale of quiet bands, without naming per-channel/per-group granularity or clipping calibration.",
                "misconception": "Concludes 4-bit integers are fundamentally too small for audio filters and insists on keeping 16-bit floats everywhere."
            },
            "precise_terms": [
                {"term": "Affine Linear Quantization (r = S(q - Z))", "plain_meaning": "Mapping continuous numbers onto evenly spaced integer ticks using a scale S and zero-point Z"},
                {"term": "Per-Channel / Per-Group Granularity", "plain_meaning": "Giving each row or small group of numbers its own fitted ruler so outliers do not crush neighbors"},
                {"term": "Quantization-Aware Training (QAT & STE)", "plain_meaning": "Simulating rounding during training so weights adjust to survive low-bit ticks"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec05 Slides 12-62: Floating-Point Formats, K-Means Quantization, Linear Quantization & MatMul",
                    "Lec06 Slides 10-77: PTQ Granularity, Dynamic Range (Min-Max/KL/MSE), QAT, Binary/Ternary, HAQ Mixed-Precision"
                ],
                "evidence_boundaries": "Lectures 5 and 6 derive integer-only linear arithmetic, granularity trade-offs, PTQ calibration, QAT, and HAQ mixed precision; outlier MSE reduction is verified in experiments/run_all.py.",
                "verification_script": "experiments/run_all.py"
            }
        }
    },
    {
        "id": "course_concept:once-for-all-supernet-decoupled-nas",
        "title": "Once-for-All Supernets & Decoupled Hardware-Aware NAS",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-08.txt",
        "why_ladder": {
            "what_changed": "Training one weight-sharing supernet (Once-for-All) via progressive shrinking so training is decoupled from architecture search across diverse hardware targets.",
            "why_it_helps": "Every candidate subnetwork inherits already-trained weights from the shared supernet and is evaluated with fast accuracy and latency predictors, removing the need to train each candidate from scratch.",
            "why_that_matters": "Training thousands of candidate architectures from scratch for every new phone, GPU, or microcontroller explodes search compute linearly with the number of deployment targets.",
            "fundamental_limit": "sample_support",
            "simple_picture": "Picture tailoring one adjustable jacket with zip-off sleeves and liners once, instead of weaving a brand-new bolt of cloth from scratch for every single customer who walks into the store.",
            "disproof_test": "If subnetworks sliced from a progressively shrunk supernet rank no better than random guesses compared to training each candidate from scratch, then weight sharing does not preserve architectural ranking."
        },
        "mml": {
            "question_and_purpose": "How can you find a custom neural network for dozens of different devices without spending thousands of GPU hours training each one?",
            "everyday_words": ["train", "share", "slice", "device", "checks", "once"],
            "layer_1_plain_answer": "Classic search trains every candidate network from scratch, which wastes huge compute whenever a new device appears. Instead, you train one large parent network once so smaller slices share its learned weights. Then a fast search picks the best slice for each device using quick speed checks.",
            "answer_changing_condition": "If you only ever deploy to one fixed chip and never change latency budgets, a single direct hardware-aware search can be simpler than training a full supernet.",
            "familiar_situation": "Recording one high-resolution master movie once and exporting phone, tablet, and TV cuts on demand, rather than refilming the movie for every screen size.",
            "what_analogy_does_not_preserve": "Downscaling a movie never changes how the actors move, whereas shrinking a neural network's depth, width, and kernel size creates interference between subnetworks unless progressive shrinking schedules them carefully.",
            "transfer": {
                "unfamiliar_puzzle": "A robotics company ships the same vision task across five drone chips with different battery and latency caps. Engineering time is bogged down retraining five separate models every quarter. How does decoupled supernet search change their workflow?",
                "same_mechanism_note": "Both cases hit sample_support / search-evaluation cost: amortizing training into one shared supernet turns per-device specialization into a fast lookup-and-slice step."
            },
            "rubric": {
                "strong": "Proposes training one weight-sharing supernet (via progressive shrinking) once per data refresh, paired with hardware-specific latency lookup tables/predictors to extract all five drone subnetworks without retraining each from scratch.",
                "partial": "Suggests using Neural Architecture Search or pruning a large model for each drone, without explaining weight sharing or decoupling training from hardware search.",
                "misconception": "Assumes you must run a separate reinforcement learning NAS loop from scratch for each of the five chips."
            },
            "precise_terms": [
                {"term": "Once-for-All (OFA) Supernet", "plain_meaning": "One shared parent network trained once so millions of smaller slices work without retraining"},
                {"term": "Progressive Shrinking", "plain_meaning": "Gradually training smaller slices inside the parent network from largest to smallest to prevent interference"},
                {"term": "Hardware Latency Lookup Table / Predictor", "plain_meaning": "A fast estimator that predicts a slice's real device speed without benchmarking every candidate live"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec07 Slides 41-69: From Manual Design to Automatic Design, Search Space, Search Strategy",
                    "Lec08 Slides 5-75: Accuracy Estimation Strategy, Diverse Platforms, Once-for-All Network, OFA on Diverse HW Platforms"
                ],
                "evidence_boundaries": "Lectures 7 and 8 cover NAS search spaces, supernet weight sharing, progressive shrinking, and OFA deployment across CPUs/GPUs/MCUs; exact VWW supernet search is practiced in Lab 3.",
                "verification_script": "none"
            }
        }
    },
    {
        "id": "course_concept:edge-hardware-co-design-naas",
        "title": "Joint Model-Accelerator Co-Design (NAAS & Depthwise Primitives)",
        "kind": "course_concept",
        "source": "raw-material/slides/text/lec-08.txt",
        "why_ladder": {
            "what_changed": "Co-searching neural network architecture choices (depthwise separable blocks, channel widths, kernel sizes) together with accelerator hardware parameters (PE array shape, buffer sizes, dataflow mapping) in one joint loop (NAAS).",
            "why_it_helps": "Aligning layer tensor dimensions and channel counts with the accelerator's array width and on-chip buffer size prevents partially empty compute arrays and unnecessary off-chip spills.",
            "why_that_matters": "Optimizing a network for generic FLOPs on a fixed chip leaves hardware array dimensions and memory hierarchy mismatched to the workload, wasting silicon area and energy.",
            "fundamental_limit": "boundary_constraint",
            "simple_picture": "Picture designing shipping containers and cargo ships together: if boxes are an odd width that leaves a third of every ship bay empty, shrinking the boxes slightly wastes space unless ship bays and boxes match.",
            "disproof_test": "If searching the neural network and the accelerator architecture separately achieves the exact same latency-energy frontier as joint co-search, then cross-boundary coupling between model dimensions and hardware array geometry is negligible."
        },
        "mml": {
            "question_and_purpose": "Why does designing the neural network and the AI chip separately leave speed and battery life on the table?",
            "everyday_words": ["box", "bay", "fit", "match", "waste", "together"],
            "layer_1_plain_answer": "A chip has fixed grid bays and small local storage, while a network picks box sizes for its layers. When teams pick them separately, awkward box sizes leave half the chip bays empty and waste energy. Designing both together makes the layer sizes match the chip's exact layout.",
            "answer_changing_condition": "If the hardware chip is already fabricated and fixed in silicon, you can only adapt the network and compiler schedule to fit its existing bays.",
            "familiar_situation": "Designing a kitchen's cabinets and storage bins together so every shelf fills edge-to-edge with zero dead gaps.",
            "what_analogy_does_not_preserve": "Kitchen shelves only care about static volume, whereas AI accelerators also depend on dataflow scheduling (weight-stationary vs output-stationary) and layer-to-layer activation reuse.",
            "transfer": {
                "unfamiliar_puzzle": "A custom silicon startup builds a 32x32 systolic array chip, then runs an off-the-shelf mobile network whose early layers have 18 channels. Utilization sits near 55%. How should co-design address this?",
                "same_mechanism_note": "Both cases hit boundary_constraint: hardware array geometry imposes discrete tiling boundaries, so unaligned channel dimensions leave compute lanes idle."
            },
            "rubric": {
                "strong": "Points out the mismatch between 18 channels and the 32-wide array boundary; recommends aligning channel counts to multiples of array width (or co-searching array dimensions and dataflow alongside the model).",
                "partial": "Notes that 18 does not divide 32 cleanly and wastes lanes, without connecting to joint model-hardware co-design or dataflow mapping.",
                "misconception": "Assumes increasing the network's depth or pruning individual weights inside the 18 channels will fix the 32-wide array underutilization."
            },
            "precise_terms": [
                {"term": "Neural Accelerator Architecture Search (NAAS)", "plain_meaning": "Searching neural network layer shapes and chip bay/buffer layouts together in one loop"},
                {"term": "Depthwise Separable Convolution", "plain_meaning": "Splitting spatial filtering and channel mixing into two smaller steps that trade arithmetic for memory reuse"},
                {"term": "Array Utilization / Mapping Dataflow", "plain_meaning": "How cleanly a layer's box dimensions fill the chip's physical compute grid without idle bays"}
            ],
            "evidence": {
                "source_spans": [
                    "Lec07 Slides 5-35: Recap Primitive Operations, Depthwise/Group Convolution, Classic Building Blocks",
                    "Lec08 Slides 80-97: Neural Accelerator Architecture Search (NAAS)"
                ],
                "evidence_boundaries": "Lectures 7 and 8 cover depthwise/inverted-bottleneck primitives and NAAS joint architecture-accelerator co-search; physical silicon tape-out costs are outside lecture scope.",
                "verification_script": "none"
            }
        }
    }
]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for spec in PACKETS:
        src = spec["source"]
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
        print(f"Wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
