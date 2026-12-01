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
