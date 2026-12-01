# mit-65940-efficient-ai-concepts-research — Why does adding more GPUs often waste half the cluster on network waits, and how do ZeRO and 3D parallelism fix it?

# Wave 3 · Pillar 11: 3D Distributed Training (DP/TP/PP/SP), Collective Comm & ZeRO/FSDP

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `feedback_or_delay`
- **Status:** Evidence-pinned PhD-depth local survey (`claims_allowed: false` until human Meaning Review)

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-19.txt` (103 slides) — SHA-256 `9354f731879f050f…`
- `analysis/lectures/lec-19.md` — SHA-256 `63a7ccf6c6743bec…`
- `analysis/why-ladder/distributed-parallelism-dp-tp-pp-zero.json` — SHA-256 `551788f7f4ea6958…`

## Scope & Local Evidence
Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 19 (`lec-19.txt`, 103 slides, and `analysis/lectures/lec-19.md`).
- Covers Data Parallelism (DP), Tensor Parallelism (TP), Pipeline Parallelism (PP), Sequence Parallelism (SP), Parameter Server vs. Ring and Recursive-Halving All-Reduce, and **ZeRO-1 / ZeRO-2 / ZeRO-3 / FSDP** memory-state sharding.

## Mathematical Derivations & Hardware Equations
1. **Collective Communication Complexity (`N` GPUs, message size `M`, link bandwidth `B`, latency `α`):**
   - **Parameter Server:** `T_PS = 2 N M / B` (bottlenecked at central server, scales linearly with `N`).
   - **Ring All-Reduce:** `T_ring = 2 (N - 1) α + 2 ((N - 1) / N) (M / B)` — bandwidth term stays constant (`< 2 M / B`) as `N → ∞`, ideal for large gradient tensors.
   - **Recursive-Halving / Doubling All-Reduce:** `T_rh = 2 log_2(N) α + 2 ((N - 1) / N) (M / B)` — logarithmic latency for small/medium tensors.
2. **ZeRO / FSDP Memory Sharding per GPU (`P` params, `N` GPUs):**
   - Standard DP (redundant copies): `16 P` bytes (`2P` weights + `2P` grads + `12P` FP32 master/Adam).
   - **ZeRO-1** (shard optimizer): `4P + 12P/N`.
   - **ZeRO-2** (shard optimizer + grads): `2P + 14P/N`.
   - **ZeRO-3 / FSDP** (shard optimizer + grads + weights): `16P/N` (linear `N×` memory reduction!).
3. **Pipeline Parallelism Bubble Fraction:**
   - For `p` pipeline stages and `m` microbatches: `F_bubble = (p - 1) / (m + p - 1)`. Keeping bubble `< 15%` requires `m >= 6 p`.

## Evidence Boundaries
Lecture 19 covers DP, TP, PP, SP, collective communication, and ZeRO/FSDP; Ring vs. Parameter-Server bandwidth scaling, ZeRO-1/2/3 memory per GPU, and pipeline bubble curves are verified in `labs/lab11_distributed_training_and_zero_fsdp.py`.

---

# Why does adding more GPUs often waste half the cluster on network waits, and how do ZeRO and 3D parallelism fix it?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** split, wire, ring, bubble, wave, copy

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** How do sharding redundant training copies, matching split axes to wire speed, and sending steady microbatch waves keep large GPU clusters busy?

Copying a full model onto every GPU wastes memory on duplicate optimizer tables, while central servers clog as chip counts grow. Passing updates around a ring, sharding each copy across chips, and matching splits to fast local wires cuts network waits. Sending many small waves shrinks empty pipeline bubbles, unless the whole job already fits on one GPU.

## 5-Rung Why-Ladder (Fundamental Limit: `feedback_or_delay`)
1. **What changed:** Replacing central Parameter Servers and unsharded Data Parallelism with Ring/Recursive-Halving All-Reduce, ZeRO-1/2/3 (FSDP) state sharding, intra-node NVLink Tensor Parallelism, and microbatched Pipeline Parallelism.
2. **Why it helps:** Ring All-Reduce keeps per-GPU bandwidth constant as cluster size grows, ZeRO-3 divides 16P training bytes linearly by N GPUs, NVLink TP hides per-layer sync latency, and high microbatch count m shrinks pipeline bubbles `(p-1)/(m+p-1)`.
3. **Why that matters:** Training frontier models across hundreds of GPUs hits synchronization delay, redundant HBM state limits, and pipeline idle bubbles whenever communication outruns local compute.
4. **Simple picture:** Picture an assembly line across two buildings: workers at the same table pass parts every second, buckets travel in a neat circle instead of crowding one boss, and steady crates flow across the street so nobody sits idle.
5. **What would disprove it:** If a central Parameter Server scales bandwidth as flatly as Ring All-Reduce across 64 GPUs, or if 8-way Tensor Parallelism over slow Ethernet matches intra-node NVLink TP, then interconnect synchronization delay is not governing cluster scaling.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Running a restaurant kitchen where prep, grill, and plating stations stay busy only when orders flow in a continuous wave rather than finishing one entire table before starting the next.
- **Where the analogy breaks:** Kitchen stations pass plates forward only, whereas distributed training sends backward gradients in reverse order (1F1B schedules) and synchronizes weight shards via All-Gather and Reduce-Scatter collectives.
- **Boundary / counterexample:** If a model and its optimizer state already fit comfortably on one GPU with large batch size, multi-GPU sharding adds pure communication latency with zero memory benefit.
- **Transfer puzzle:** A team trains a 70B model on 64 GPUs (8 servers × 8 NVLink GPUs, Ethernet between servers) using a central Parameter Server, cross-server 8-way TP, and p=8 pipeline stages with m=4 microbatches. *Predict the three distinct bottlenecks killing cluster utilization and name the exact 3D + collective remapping that fixes all three.*
  - *Strong answer:* Fixes all three: (1) replaces Parameter Server with Ring/Recursive-Halving All-Reduce, (2) moves 8-way TP inside each 8-GPU NVLink server while using PP + ZeRO/FSDP across servers, and (3) increases microbatches m (e.g. m >= 32) to cut the (p-1)/(m+p-1) bubble from 63.6% down below 18%.
  - *Common misconception:* Assumes adding more GPUs or switching to unsharded Data Parallelism fixes inter-node TP stalls and 70B memory limits.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Ring vs. Recursive-Halving All-Reduce** (Bandwidth-optimal ring transfers (2(N-1)/N * M/B) vs. logarithmic-latency halving), **ZeRO-1 / ZeRO-2 / ZeRO-3 (FSDP)** (Sharding redundant optimizer, gradient, and weight copies across N GPUs down to 16P/N bytes), **Pipeline Bubble Fraction (p-1)/(m+p-1)** (The exact fraction of GPU time lost to stage startup and flush waits)
- **Source:** `research/deep-surveys/distributed-training-and-zero-fsdp.md` (SHA-256: `271854603c9340f0…`)
- **What proof does not establish:** Lecture 19 covers DP, TP, PP, SP, collective communication, and ZeRO/FSDP; fault tolerance and straggler recovery at 10,000+ GPU scale are outside Part I scope.
