# Ring Collective Communication and Full State Sharding Eliminate Central Bottlenecks Across 64 GPUs

- **Domain:** `mit-65940-efficient-ai-concepts-research`
- **Primary Fundamental Limit:** `feedback_or_delay`
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`

Why does a central parameter server choke as GPU count grows, and how do Ring All-Reduce and ZeRO-3/FSDP shrink per-GPU state 64× across 64 GPUs?

## Verified Local Source Files (SHA-256 Pinned)

- `raw-material/slides/text/lec-19.txt` (103 slides) — SHA-256 `9354f731879f050f…`
- `analysis/lectures/lec-19.md` — SHA-256 `63a7ccf6c6743bec…`
- `analysis/why-ladder/distributed-parallelism-dp-tp-pp-zero.json` — SHA-256 `551788f7f4ea6958…`

## Scope & Local Evidence

Dedicated deep-dive chapter for MIT 6.5940 Fall 2026 Lecture 19 (`raw-material/slides/text/lec-19.txt`, 103 slides, and `analysis/lectures/lec-19.md`).

- Covers Data Parallelism (DP), Intra-Layer Matrix Splitting (TP), Pipeline Parallelism (PP), Sequence Parallelism (SP), Parameter Server versus Ring and Recursive-Halving All-Reduce, and **ZeRO-1 / ZeRO-2 / ZeRO-3 / FSDP** memory-state sharding.

## First-Principles Causal Chain

1. Standard Data Parallelism keeps a full copy of 16-bit weights, 16-bit gradients, 32-bit master weights, and Adam optimizer states (`16P` bytes, or `1,120.0 GB` for a 70B model) on every single GPU, overflowing 80 GB chips.
2. Sending every worker's gradients through a single Parameter Server creates an `N×` bandwidth bottleneck (`65.02×` worse at `N = 64` GPUs), whereas Ring All-Reduce spreads communication evenly across all peers so per-link volume stays bounded below `2 M / B`.
3. Sharding optimizer states, gradients, and weights across all `N` workers (`ZeRO-3 / FSDP`) shrinks per-GPU memory linearly by `N×` (`1,120.0 GB` → `17.5 GB` across 64 GPUs), while feeding `m >= 6 p` microbatches into pipeline stages keeps idle bubbles below `15%`.

## Mathematical Derivations & Hardware Equations

1. **Collective Communication Complexity (`N` GPUs, message size `M`, link bandwidth `B`, latency `α`):**
   - **Parameter Server:** `T_PS = 2 N M / B` (bottlenecked at central server, scales linearly with `N`; `65.02×` slower bandwidth scaling at `N = 64`).
   - **Ring All-Reduce:** `T_ring = 2 (N - 1) α + 2 ((N - 1) / N) (M / B)` — bandwidth term stays constant (`< 2 M / B`) as `N → ∞`, ideal for large gradient arrays.
   - **Recursive-Halving / Doubling All-Reduce:** `T_rh = 2 log_2(N) α + 2 ((N - 1) / N) (M / B)` — logarithmic latency for small and medium arrays.
2. **ZeRO / FSDP Memory Sharding per GPU (`P` params, `N` GPUs):**
   - Standard DP (redundant copies): `16 P` bytes (`2P` weights + `2P` grads + `12P` 32-bit master/Adam; `1,120.0 GB` for 70B).
   - **ZeRO-1** (shard optimizer): `4P + 12P/N` (`293.1 GB` at `N = 64`).
   - **ZeRO-2** (shard optimizer + grads): `2P + 14P/N` (`155.3 GB` at `N = 64`).
   - **ZeRO-3 / FSDP** (shard optimizer + grads + weights): `16P/N` (linear `N×` memory reduction: `17.5 GB` at `N = 64`).
3. **Pipeline Parallelism Bubble Fraction:**
   - For `p` pipeline stages and `m` microbatches: `F_bubble = (p - 1) / (m + p - 1)`. At `p = 8`, `m = 4` yields a `63.64%` idle bubble, while `m = 48` shrinks the bubble to `12.73%`.

## Evidence Boundaries

Lecture 19 covers DP, TP, PP, SP, collective communication, and ZeRO/FSDP. Ring versus Parameter-Server bandwidth scaling (`65.02×`), ZeRO-1/2/3 memory per GPU (`1,120.0 GB` → `17.5 GB`), and pipeline bubble curves (`63.64%` → `12.73%`) are verified in `labs/lab11_distributed_training_and_zero_fsdp.py`.
