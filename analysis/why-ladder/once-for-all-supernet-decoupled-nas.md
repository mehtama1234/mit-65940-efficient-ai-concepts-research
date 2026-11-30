# Once-for-All Supernets & Decoupled Hardware-Aware NAS

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:once-for-all-supernet-decoupled-nas`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-08.txt`
- **SHA-256:** `e55c56572dad54e113ca3379b8511079325d3cb1344fbd7caf3f5dca1a928bcc`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Training one weight-sharing supernet (Once-for-All) via progressive shrinking so training is decoupled from architecture search across diverse hardware targets.
2. **Why it helps:** Every candidate subnetwork inherits already-trained weights from the shared supernet and is evaluated with fast accuracy and latency predictors, removing the need to train each candidate from scratch.
3. **Why that matters (`sample_support` limit):** Training thousands of candidate architectures from scratch for every new phone, GPU, or microcontroller explodes search compute linearly with the number of deployment targets.
4. **Simple picture:** Picture tailoring one adjustable jacket with zip-off sleeves and liners once, instead of weaving a brand-new bolt of cloth from scratch for every single customer who walks into the store.
5. **Disproof test:** If subnetworks sliced from a progressively shrunk supernet rank no better than random guesses compared to training each candidate from scratch, then weight sharing does not preserve architectural ranking.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `train`, `share`, `slice`, `device`, `checks`, `once`
- **Question & purpose:** How can you find a custom neural network for dozens of different devices without spending thousands of GPU hours training each one?
- **Plain answer:** Classic search trains every candidate network from scratch, which wastes huge compute whenever a new device appears. Instead, you train one large parent network once so smaller slices share its learned weights. Then a fast search picks the best slice for each device using quick speed checks.
- **Answer-changing condition:** If you only ever deploy to one fixed chip and never change latency budgets, a single direct hardware-aware search can be simpler than training a full supernet.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Recording one high-resolution master movie once and exporting phone, tablet, and TV cuts on demand, rather than refilming the movie for every screen size.
- **What the analogy does NOT preserve:** Downscaling a movie never changes how the actors move, whereas shrinking a neural network's depth, width, and kernel size creates interference between subnetworks unless progressive shrinking schedules them carefully.
- **Unfamiliar transfer puzzle:** A robotics company ships the same vision task across five drone chips with different battery and latency caps. Engineering time is bogged down retraining five separate models every quarter. How does decoupled supernet search change their workflow?
- **Same mechanism:** Both cases hit sample_support / search-evaluation cost: amortizing training into one shared supernet turns per-device specialization into a fast lookup-and-slice step.

### Transfer Rubric

- **Strong:** Proposes training one weight-sharing supernet (via progressive shrinking) once per data refresh, paired with hardware-specific latency lookup tables/predictors to extract all five drone subnetworks without retraining each from scratch.
- **Partial:** Suggests using Neural Architecture Search or pruning a large model for each drone, without explaining weight sharing or decoupling training from hardware search.
- **Misconception:** Assumes you must run a separate reinforcement learning NAS loop from scratch for each of the five chips.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Once-for-All (OFA) Supernet** | One shared parent network trained once so millions of smaller slices work without retraining |
| **Progressive Shrinking** | Gradually training smaller slices inside the parent network from largest to smallest to prevent interference |
| **Hardware Latency Lookup Table / Predictor** | A fast estimator that predicts a slice's real device speed without benchmarking every candidate live |

### Evidence Boundaries

- **Boundaries:** Lectures 7 and 8 cover NAS search spaces, supernet weight sharing, progressive shrinking, and OFA deployment across CPUs/GPUs/MCUs; exact VWW supernet search is practiced in Lab 3.
- **Verification script:** `none`
- **Source spans:**
  - Lec07 Slides 41-69: From Manual Design to Automatic Design, Search Space, Search Strategy
  - Lec08 Slides 5-75: Accuracy Estimation Strategy, Diverse Platforms, Once-for-All Network, OFA on Diverse HW Platforms
