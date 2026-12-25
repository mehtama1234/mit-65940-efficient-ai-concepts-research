# Product 03: Hardware-Co-Designed Edge & Robotics Studio (TinyForge)

- **Colliding Fundamental Limits:** `boundary_constraint × sample_support`
- **current leading Paper Stack:** Once-for-All (OFA), TinyNAS, MCUNetV2 Patch-Based Inference, TinyEngine AOT Codegen, Knowledge Student copying, NetAug, NAAS

## 1. The First-Principles Bottleneck

Robotics, wearable, and IoT teams waste months manually shrinking vision/control models only to crash on early-layer peak fast on-chip scratchpad limits or miss millisecond battery budgets.

## 2. North-Star System Architecture & Wedge

A constraint-driven edge compiler where engineers declare `(Flash KB, fast on-chip scratchpad KB, Latency ms, Watts)` → slices an OFA supernet without retraining from scratch → distills with soft teacher targets + NetAug → schedules MCUNetV2 patch-based execution for early high-res stages → emits zero-interpreter-overhead TinyEngine C/SIMD/CUDA binaries.

## 3. Two-Week Prototype

Build a CLI taking a target MCU/edge-GPU memory & latency cap and emitting a verified MCUNetV2 patch-scheduled schedule + peak-fast on-chip scratchpad report verified against Lab 04 bounds.

## 4. Falsification Threshold

Kill if patch border recomputation erases latency gains on target edge sensors or if customer hardware diversity is too low to justify OFA supernet amortization.
