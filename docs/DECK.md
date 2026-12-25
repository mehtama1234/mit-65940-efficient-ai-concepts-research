---
marp: true
theme: default
paginate: true
title: "Efficient AI Systems From Wires to Clusters"
description: "First-principles guide to MIT 6.5940 efficient AI computing, from memory wires to multi-chip clusters (claims_allowed: false)."
---

# Moving Weights Over Memory Wires Caps AI Speed Long Before Math Units Fill Up

- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`
- **Evidence Base:** Local surveys in `research/deep-surveys/` and reproducible Python simulations in `data/exports/lab-verification-results.json`

Why do fast AI chips sit over 99% idle when writing one word at a time, and how do twelve verified hardware-aware designs remove wire, storage, and cluster stalls?

<!--
Speaker Notes:
Open with the governance boundary: every number in this deck is verified by deterministic deterministic math models and inspected MIT 6.5940 Fall 2026 lecture slides. No live hardware benchmarks are fabricated, and claims_allowed remains false pending human review.
-->

---

# Slide 2 · Fast Chips Wait on Wires (`Lab 01`)

Why does single-user word generation use only `0.34%` of H100 compute?

- H100 balance point: **`295.22` math operations per byte** (`989 trillion math steps per second` compute vs. `3.35 TB/s` memory wire speed).
- Single-user reply (`B = 1`) does `~1.0` op/byte → **`0.34%` utilization** (`99.66%` idle).
- Batching `B = 512` prompts reaches **`100.0%` utilization**.
- Keeping attention tiles in fast on-chip scratchpad memory cuts main-memory traffic **`17.0×`** at `4,096` sequence length (`68.0 MB` → `4.0 MB`).

---

# Slide 3 · Unstructured Pruning Hurts, 2:4 Sparsity Helps (`Lab 02`)

Why does deleting half the weights make a layer larger and slower?

- **Dense (`4096 × 4096`, 16-bit):** `32.0 MB` contiguous storage.
- **50% Unstructured CSR:** **`48.02 MB`** (pointer tables exceed saved weights) and **`0.91×`** speed.
- **2:4 Structured Sparsity:** Two non-zeros per four contiguous weights (`2-bit` mask) → **`18.0 MB`** and **`1.72×`** effective speedup.

---

# Slide 4 · Small Groups Isolate 4-Bit Outliers (`Lab 03`)

Why does one `50×` weight spike ruin 4-bit accuracy across a whole layer?

- Whole-array 4-bit scaling stretches one step size across all weights → **`0.25027` MSE**.
- Per-group `G = 32` scaling isolates spikes → **`0.13045` MSE**.
- Per-group `G = 16` scaling cuts error **`3.5×`** to **`0.07159` MSE**.

---

# Slide 5 · Spatial Patching Fits Vision Inside 256 KB (`Lab 04`)

Why do early vision layers crash a `256 KB` microcontroller when weights fit in `1 MB` Flash?

- Full-frame early activations require **`1,568.0 KB`** (`>6×` over `256 KB` working memory).
- Slicing early layers into **`4 × 4` spatial patches** cuts peak working memory **`12.25×`** to **`128.0 KB`**.
- One weight-sharing `Once-for-All` supernet saves **`16.67×`** training cost across `20` hardware targets.

---

# Slide 6 · Migrating Spikes & Paging Saved Notes (`Lab 05`)

Why do `1%` activation spikes and contiguous chat buffers starve serving throughput?

- **outlier-smoothing rounding:** Shifts scale from `50×` activation spikes onto weights → **`28.82×` lower 4-bit error** (`0.08704` → `0.00302`).
- **Contiguous past-word note Buffers:** Waste **`64.65%`** of memory on empty future slots.
- **PagedAttention (`16-word` blocks):** Drops waste to **`1.11%`** and lifts concurrent batch capacity **`2.8×`**.

---

# Slide 7 · Thin Adapters Fit 32B Adaptation on One GPU (`Lab 06`)

Why does updating all weights of a 32B model take `512 GB`, while `QLoRA` fits on `48 GB`?

- **Full Weight Updating:** `16 bytes/param` (weights + grads + 32-bit Adam) → **`512.0 GB`**.
- **LoRA (16-bit frozen base + adapters):** **`66.6 GB`**.
- **QLoRA (4-bit NF4 frozen base + adapters):** **`20.2 GB`** (**`25.4×` smaller**), merging back with zero extra inference delay.

---

# Slide 8 · Pinning Opening Sink Words for 128k Context (`Lab 07`)

Why do `75%` of attention heads only need `4` opening sink words plus a local window?

- At `131,072` words (`128k`), dense saved notes require **`16.0 GB`** per single conversation.
- Softmax normalization dumps excess probability mass onto the first `4` words (**attention sinks**).
- Keeping full history only for **`25%` retrieval heads** (`DuoAttention` / `LServe`) cuts memory and decode reads **`3.91×`** (`16.0 GB` → **`4.09 GB`**).

---

# Slide 9 · Visual Compression & Tiny Capacity (`Lab 08` – `Lab 10`)

Why do `1024px` images and tiny models hit quadratic and sample-support walls?

- **`Lab 08` (`32×` DC-AE + Pipelining):** Cuts `1024px` attention pairs **`256×`** (`16,384` → `1,024` patches); `m = 32` microbatches cut `p = 8` pipeline bubbles from **`63.64%`** to **`17.95%`**.
- **`Lab 09` (Soft Teacher Scores & `NetAug`):** Temperature `T = 4` lifts signal entropy from `0.0` to **`1.798` bits** (`44.07%` cousin mass); `NetAug` adds **`0.0%` test-time ops**.
- **`Lab 10` (`ReLU` Linear Attention & `VAR`):** Cuts `1024px` attention ops **`64.01×`** (`2,147.48M` → `33.55M`) and image steps **`102.4×`** (`1,024` → `10` scales).

---

# Slide 10 · 64-GPU Sharding, WAN Overlap & Laptop Decode (`Lab 11` – `Lab 12`)

Why do 64-GPU clusters and 16 GB laptops still hit network and speed-of-light walls?

- **`Lab 11` (`ZeRO-3` + Ring All-Reduce):** Shrinks 70B per-GPU state **`64×`** (`1,120.0 GB` → **`17.5 GB`**); Ring avoids a **`65.02×`** Parameter Server bottleneck; `m = 48` cuts bubbles to **`12.73%`**.
- **`Lab 12` (Gradient Compression & `DGA`):** `PowerSGD` (`r = 4`) cuts gradient traffic **`512.0×`**; `1-Bit` cuts **`31.8×`**; `DGA` (`D = 4`) hides a `120 ms` WAN stall for a **`5.0×` speedup**.
- **`Lab 12` (Serving & Laptop):** Disaggregated Prefill–Decode cuts reply delay from **`55.0 ms` to `22.0 ms`**; 4-bit weights lift 8B laptop decode on `200 GB/s` RAM from **`12.31` to `44.44` words/s** (`3.61×`).

---

# What Remains Unverified Until Human Review

- **Evidence Files:** Local surveys in `research/deep-surveys/` and reproducible math models in `data/exports/lab-verification-results.json`.
- **Honest Boundary:** Lectures 20–21 remain TBA on the course schedule; no guest-lecture claims are fabricated.
- **Gate:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false` until human Meaning Review.
