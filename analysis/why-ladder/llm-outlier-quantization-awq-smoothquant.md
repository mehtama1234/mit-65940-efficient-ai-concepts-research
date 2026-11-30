# LLM Activation Outliers, SmoothQuant & Activation-Aware Weight Quantization (AWQ)

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:llm-outlier-quantization-awq-smoothquant`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-13.txt`
- **SHA-256:** `0b624a981a9bcd015184544f4322875dea480b8b6038bef89f5770690ac48c76`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Migrating quantization difficulty from outlier-heavy activations into smooth weights (SmoothQuant) and protecting the 1% salient weight channels scaled by activation magnitude (AWQ) instead of naive uniform rounding.
2. **Why it helps:** Dividing outlier activation channels by a per-channel factor and multiplying the matching weight channels preserves the exact dot product while shrinking activation spikes so 8-bit or 4-bit integer buckets stop clipping normal values.
3. **Why that matters (`information` limit):** In large language models, a tiny fraction of fixed activation channels carry magnitudes 100x larger than average; naive low-bit quantization lets those few spikes crush the precision of 99% of channels.
4. **Simple picture:** Picture two people splitting a heavy trunk across a narrow bridge: shifting half the load from the overloaded person onto the person walking empty-handed keeps the total cargo identical while letting both cross safely.
5. **Disproof test:** If uniform per-tensor INT4 quantization matches SmoothQuant or AWQ perplexity on a 7B+ LLM with strong activation outlier channels, then outlier-driven dynamic range distortion is not the cause of degradation.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `spike`, `shift`, `weight`, `balance`, `keep`, `exact`
- **Question & purpose:** Why does standard 4-bit or 8-bit rounding break large language models, and how does shifting scale between inputs and weights save them?
- **Plain answer:** Large language models have a few huge input spikes that stretch the rounding scale and wipe out quiet values. Because you multiply inputs by weights, you can shift part of each spike onto its matching weight and keep the final product exact. That balance lets small whole numbers hold the meaning.
- **Answer-changing condition:** If a model has flat, well-behaved inputs with no large channel spikes, plain uniform rounding works without any shift.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Changing '100 times 0.02' into '10 times 0.20' so both numbers sit comfortably in the middle of a small pocket calculator's display while giving the exact same answer.
- **What the analogy does NOT preserve:** A pocket calculator scales two single numbers, whereas SmoothQuant and AWQ must pick one fixed per-channel scale factor offline across an entire calibration dataset so scales fold cleanly into adjacent layers.
- **Unfamiliar transfer puzzle:** A team quantizes a 13B model's weights to 4 bits using weight magnitude alone, and chat quality collapses. Inspection shows 1% of input channels have 60x larger activations than the rest. What change fixes 4-bit quality without keeping those weights in 16-bit?
- **Same mechanism:** Both cases hit the information limit: salient weights are identified by large input activations rather than weight size alone, so per-channel activation-aware scaling (AWQ) protects them before rounding.

### Transfer Rubric

- **Strong:** Explains that activation magnitude identifies salient weight channels, and proposes per-channel activation-aware scaling (AWQ) or SmoothQuant migration so scaling up salient weights reduces their relative rounding error without mixed-precision hardware overhead.
- **Partial:** Notes that activation outliers hurt quantization and suggests protecting outlier channels, without explaining the mathematically equivalent scaling transform between activations and weights.
- **Misconception:** Tries to clip or delete the 1% largest activation channels, which destroys the model's core features.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **SmoothQuant (Per-Channel Migration)** | Shifting spike scale from activations onto weights with factor s so both stay balanced for INT8/INT4 |
| **Activation-Aware Weight Quantization (AWQ)** | Scaling up the ~1% salient weight channels guided by input activation size to cut rounding error |
| **Systematic Activation Outliers** | A tiny fixed set of channels in large LLMs that carry 50x-100x larger values than neighbors |

### Evidence Boundaries

- **Boundaries:** Lecture 13 covers SmoothQuant, AWQ, and QServe for LLM quantization; local outlier MSE reduction is demonstrated in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec13 Slides: LLM Quantization, Activation Outliers, SmoothQuant, AWQ, QServe (W4A8KV4)
  - Lab 4 Quantization: OPT-1.3B quantization and outlier protection
