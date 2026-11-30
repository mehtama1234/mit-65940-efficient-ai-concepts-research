# Roofline Arithmetic Intensity & Memory-Bandwidth Walls

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:roofline-arithmetic-intensity-wall`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-02.txt`
- **SHA-256:** `d29a07d9ecf7f781a4cd1261a45977847c7503cb8b52ad8f1642038575fecae9`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Evaluating neural network layers by arithmetic intensity (operations per byte moved) on a roofline curve instead of counting FLOPs or parameter count alone.
2. **Why it helps:** Comparing a layer's operations-per-byte ratio against the chip's ridge point reveals whether execution time is capped by memory transfer speed or by math unit throughput.
3. **Why that matters (`waiting_or_movement` limit):** Moving one number from off-chip DRAM costs orders of magnitude more time and energy than multiplying it, so low-reuse layers leave compute cores sitting idle waiting on memory wires.
4. **Simple picture:** Picture a fast chef who can chop ten vegetables per second, standing idle because a single narrow hallway only lets one helper walk one carrot from the pantry every second.
5. **Disproof test:** If cutting off-chip memory bandwidth in half leaves single-token decode latency unchanged while math units stay busy, then data movement is not the limiting wall.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `math`, `carried`, `wait`, `reuse`, `hallway`, `speed`
- **Question & purpose:** Why can a model with fewer math steps still run slower on a fast chip than a heavier model?
- **Plain answer:** Every number must be carried from slow storage before the chip can do math on it. If the chip does only one quick math step per number carried, the workers wait by the hallway most of the time. Real speed rises only when each carried number gets reused across many math steps.
- **Answer-changing condition:** If a layer reuses each loaded number enough times to cross the chip's balance point, hallway waiting stops and raw math speed becomes the true ceiling.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Washing one dish at a time by walking to the pantry for a drop of soap per plate, versus bringing the whole soap bottle once to wash a full stack of plates.
- **What the analogy does NOT preserve:** In a kitchen you only carry soap once, whereas on a GPU you can overlap some data fetching with math using small fast on-chip buffers and batching across many inputs.
- **Unfamiliar transfer puzzle:** A team replaces a standard 3x3 layer with a smaller layer that has half the math count, yet phone inference latency gets worse. Explain why cutting math did not cut wall-clock time.
- **Same mechanism:** Both cases are governed by waiting_or_movement: when operations per byte drop below the hardware ridge point, memory transfer time dominates total latency.

### Transfer Rubric

- **Strong:** Identifies that the smaller layer has lower arithmetic intensity (fewer ops per byte fetched), pushing execution into the memory-bandwidth-bound region of the roofline so cores wait on data movement.
- **Partial:** Notes that FLOPs do not equal latency or mentions memory overhead, without linking operations-per-byte reuse to the chip's bandwidth vs compute ceiling.
- **Misconception:** Assumes fewer math operations always guarantee lower latency and blames compiler bugs or noisy timers instead of memory traffic.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Arithmetic Intensity (FLOPs/Byte)** | How many math steps the chip finishes for each byte carried from memory |
| **Roofline Ridge Point** | The reuse threshold where hallway waiting ends and raw math speed takes over |
| **Memory-Bandwidth Bound** | The regime where fast math cores sit idle waiting for numbers to arrive from storage |

### Evidence Boundaries

- **Boundaries:** Slides establish why #Parameters and MACs alone mispredict latency and introduce latency/throughput and hardware efficiency metrics; exact H100 numbers are verified locally in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec02 Slides 50-78: Latency vs. Throughput, #Parameters, MACs/FLOPs, Efficiency of Neural Networks
  - Lab 1 GPU Basics: Roofline model and prefill vs decode arithmetic intensity
