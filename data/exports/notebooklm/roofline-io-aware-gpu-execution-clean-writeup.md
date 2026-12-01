# Why do fast AI chips spend most of their time waiting on memory wires instead of doing math? — Clean Companion Writeup

> **Domain:** `mit-65940-efficient-ai-concepts-research` · **Fundamental Limit:** `waiting_or_movement` · **Status:** `draft_awaiting_meaning_review`

## 1. Plain-Language Takeaway
**Puzzle:** Why can a smaller model with fewer math steps still run slower on a fast chip than a heavier model?

Every number must be carried from slow storage to a fast local desk before the chip can work on it. If the chip does only one quick step per number and pauses between tiny calls, workers wait by the door most of the time. Real speed jumps only when you reuse numbers on the desk and cut extra trips, unless the work is already big enough to keep every math unit busy.

## 2. 5-Rung Why-Ladder
1. **What changed:** Evaluating layers by arithmetic intensity (ops per byte) on a roofline curve, tiling attention inside fast on-chip SRAM (FlashAttention), capturing static steps in CUDA Graphs, and compiling model-specific code with in-place buffers (TinyEngine).
2. **Why it helps:** Keeping active tiles on fast on-chip SRAM avoids repeated off-chip HBM round-trips, CUDA Graphs eliminate CPU launch stalls, and TinyEngine strips runtime interpreter metadata and duplicate buffers.
3. **Why that matters:** Moving one byte from off-chip DRAM/HBM takes orders of magnitude more time and energy than doing a multiply-add, so low-reuse ops leave compute cores sitting idle waiting on memory wires.
4. **Simple picture:** Picture a fast chef who can chop ten carrots per second standing idle because one narrow hallway only lets a helper carry one carrot from the distant pantry at a time.
5. **What would disprove it:** If cutting off-chip memory bandwidth in half leaves single-token decode latency unchanged while math units stay near 100% busy, then data movement is not the limiting wall.

## 3. Analogy & Where It Breaks
- **Familiar example:** Washing one plate at a time by walking to the pantry for a drop of soap per plate, versus bringing the whole soap bottle to the sink once for a stack of fifty plates.
- **Where it breaks:** A kitchen counter holds arbitrary bottles, whereas on-chip GPU SRAM has a strict fixed kilobyte budget that forces exact tile dimensions and online rescaling of running softmax sums.

## 4. Active-Recall Transfer Check
- **Scenario:** A team splits a 5-step image filter into five separate GPU calls that each write the full image back to main memory; profiling shows the GPU is busy only 35% of the time.
- **Question:** *Predict why cutting floating-point precision alone barely helps, and name the two execution changes that recover speed.*
- **Strong answer:** Explains the workload is memory-movement and launch-overhead bound; recommends fusing the five steps into one SRAM/register-tiled kernel and capturing static launches with a CUDA Graph.
- **Common misconception:** Assumes shrinking math precision or buying faster math cores will speed up five un-fused main-memory round-trips.
