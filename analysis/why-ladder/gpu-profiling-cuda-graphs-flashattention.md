# GPU Profiling, Kernel Launch Overhead & IO-Aware FlashAttention

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:gpu-profiling-cuda-graphs-flashattention`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-02.txt`
- **SHA-256:** `d29a07d9ecf7f781a4cd1261a45977847c7503cb8b52ad8f1642038575fecae9`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Recording GPU timelines to capture launch gaps with CUDA Graphs and tiling attention blocks inside fast on-chip SRAM (FlashAttention) instead of materializing full score tables in off-chip HBM.
2. **Why it helps:** Capturing static sequences in one CUDA Graph removes repeated CPU-to-GPU launch stalls, while SRAM tiling computes exact attention in one fused pass without writing and rereading giant intermediate tables from slow HBM.
3. **Why that matters (`waiting_or_movement` limit):** Repeatedly dispatching tiny kernels or shipping quadratic intermediate tables across off-chip memory wastes time on control and memory movement rather than useful arithmetic.
4. **Simple picture:** Picture a workshop where workers pause after every nail waiting for the boss to shout the next step, and carry half-built chairs back to the distant warehouse between every single screw.
5. **Disproof test:** If fusing attention into on-chip SRAM tiles or replaying a CUDA Graph does not shrink idle timeline gaps or off-chip HBM bytes transferred on a profiler trace, then launch overhead and intermediate HBM traffic were not the bottleneck.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `step`, `trip`, `desk`, `warehouse`, `pause`, `bundle`
- **Question & purpose:** Why can two programs that do the exact same math finish at wildly different speeds on the same chip?
- **Plain answer:** Doing the same math takes much longer if the chip pauses between every tiny step and makes extra trips to a distant warehouse. Keeping small chunks on a fast local desk lets the chip finish each bundle before writing back. Cutting pauses and warehouse trips speeds up the exact same math.
- **Answer-changing condition:** If each step is already huge enough to hide launch pauses and its scratch work fits on the fast desk, bundling and tiling add little extra gain.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Packing groceries by grabbing one item at a time from the checkout belt and walking to the car, versus loading a full basket at the counter and making one trip.
- **What the analogy does NOT preserve:** A checkout basket can hold any mix of shapes, whereas on-chip GPU SRAM has a strict fixed kilobyte size that constrains tile dimensions and requires online rescaling of running sums.
- **Unfamiliar transfer puzzle:** A developer splits a 5-step image filter into five separate GPU calls that each write a full-resolution image back to main memory. Profiling shows the GPU is busy only 35% of the time. What two changes recover the lost speed?
- **Same mechanism:** Both cases hit waiting_or_movement: separate kernels pay repeated off-chip memory round-trips and host launch gaps that fusion and graph capture eliminate.

### Transfer Rubric

- **Strong:** Recommends fusing the five elementwise steps into one tiled kernel so intermediate pixels stay in fast on-chip registers/SRAM, and capturing static launch sequences to remove host-side dispatch gaps.
- **Partial:** Suggests fusing kernels to save memory reads or batching more images, without explaining the role of on-chip SRAM vs off-chip HBM or launch gaps.
- **Misconception:** Tries to shrink the floating-point precision of the filter math first while keeping five separate memory round-trips untouched.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **IO-Aware Tiling (FlashAttention)** | Keeping small blocks of data on the fast local desk to avoid warehouse trips |
| **CUDA Graph Capture** | Bundling a fixed list of small chip steps into one replayable command to remove pauses |
| **Kernel Fusion** | Combining back-to-back math steps so intermediate results never leave fast local storage |

### Evidence Boundaries

- **Boundaries:** Lec02 introduces layer-level efficiency and latency vs throughput; Lab 1 concretizes profiling timelines, CUDA Graph replay, and FlashAttention IO-awareness.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec02 Slides 50-78: Efficiency of Neural Networks, Latency vs. Throughput
  - Lab 1 GPU Basics: Chrome trace profiling, CUDA Graphs, and FlashAttention
