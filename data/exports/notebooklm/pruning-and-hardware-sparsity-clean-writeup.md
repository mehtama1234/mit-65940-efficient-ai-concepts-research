# Why can deleting half the weights in a neural network fail to make it run any faster? — Clean Companion Writeup

> **Domain:** `mit-65940-efficient-ai-concepts-research` · **Fundamental Limit:** `waiting_or_movement` · **Status:** `draft_awaiting_meaning_review`

## 1. Plain-Language Takeaway
**Puzzle:** Why does removing half of a model's weights at random often leave real GPU speed unchanged or even slower?

Deleting weights at random scatters zeros across every row. To skip those zeros, the chip must read a bulky map of where each live number hides, breaking fast row reads. Using a neat repeating pattern lets hardware skip zeros cleanly and stay fast, unless custom sparse chips decode scattered tables directly.

## 2. 5-Rung Why-Ladder
1. **What changed:** Moving from arbitrary fine-grained unstructured pruning to structured channel pruning and hardware-aligned 2:4 N:M sparsity paired with automated per-layer ratio search (AMC/NetAdapt) and sparse MMA engines.
2. **Why it helps:** Enforcing two non-zero weights in every group of four packs values with tiny 2-bit index masks and streams contiguous rows into Sparse Tensor Cores without pointer chasing.
3. **Why that matters:** Randomly scattered zeros force heavy CSC/CSR pointer lookups and irregular memory fetches that break GPU memory coalescing and SIMD lockstep execution.
4. **Simple picture:** Picture leaving half the seats empty at random across ten buses versus canceling five whole buses: random empty seats still force drivers to haul all ten heavy buses down the road.
5. **What would disprove it:** If a commodity GPU executes a 50% randomly pruned matrix faster than a 2:4 structured matrix of equal size without custom sparse hardware, then irregular indexing is not the limiting penalty.

## 3. Analogy & Where It Breaks
- **Familiar example:** Whiting out random words across a textbook versus tearing out whole unnecessary chapters: blank spots scattered on every page barely cut page-turning time.
- **Where it breaks:** Human eyes skip blank words effortlessly, whereas GPU SIMD warps execute in lockstep and stall an entire lane group if even one thread still holds a non-zero weight.

## 4. Active-Recall Transfer Check
- **Scenario:** An edge team prunes 60% of individual weights in a speech model with intact accuracy, yet mobile inference latency gets 8% slower.
- **Question:** *Predict why pruning even further to 70% randomly will likely fail, and name the pruning change that cuts real phone latency.*
- **Strong answer:** Explains irregular sparsity adds index lookup overhead and breaks SIMD vectorization; recommends structured channel/filter pruning or hardware-supported 2:4 N:M sparsity.
- **Common misconception:** Assumes cutting more random weights automatically produces proportional wall-clock speedup.
