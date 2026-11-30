# Linear Quantization Granularity, Dynamic Range & QAT

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:linear-quantization-granularity-qat`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-06.txt`
- **SHA-256:** `f12a86891a40743162c20e494d230abe9ea4d076f964d5daa94b94acfb56d4e7`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Mapping continuous FP32 weights and activations onto low-bit integers (`r = S(q - Z)`) with per-channel or per-group scaling, calibrated clipping ranges, and quantization-aware training via straight-through estimators.
2. **Why it helps:** Assigning a separate scale factor to each channel or small group prevents one extreme outlier from stretching the rounding step size across the entire tensor, while fake quantization during training lets weights adapt around rounding noise.
3. **Why that matters (`information` limit):** Every lost bit cuts the number of representable levels in half, so a single oversized range wastes nearly all integer buckets and destroys signal information unless range and granularity match the data.
4. **Simple picture:** Picture measuring both an ant and a skyscraper with one ruler that only has sixteen tick marks: if you use one shared ruler, the ant rounds to zero, whereas giving each its own ruler preserves both.
5. **Disproof test:** If per-tensor 4-bit quantization preserves the exact same output error as per-group 4-bit quantization on layers containing 50x channel outliers, then dynamic-range stretching is not the cause of accuracy collapse.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `ruler`, `tick`, `round`, `group`, `outlier`, `fit`
- **Question & purpose:** How can shrinking 32-bit decimal weights down to 4-bit or 8-bit whole numbers keep a model's answers intact?
- **Plain answer:** Quantizing replaces fine decimals with a small ruler that has only a few evenly spaced ticks. One huge outlier stretches the ruler so small numbers round to zero and lose their meaning. Giving each small group its own fitted ruler keeps enough ticks where the numbers actually live.
- **Answer-changing condition:** If all numbers in a layer already fall in a tight, flat band with no outliers, one shared ruler fits just as well as many group rulers.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Storing both daily temperature in degrees and a person's height in inches using a 16-level scale: giving each measurement its own min-max range keeps useful detail.
- **What the analogy does NOT preserve:** Separate rulers for unrelated measurements never get multiplied together, whereas quantized neural network layers must rescale integer dot products back into matching units inside fused integer kernels.
- **Unfamiliar transfer puzzle:** A sensor team compresses audio filter weights to 4 bits using one global max value across all 128 frequency bands, and quiet bands turn to silence. What quantization change restores the quiet bands without adding more bits per weight?
- **Same mechanism:** Both cases hit the information limit: a global scale wastes quantization levels on empty range caused by loud bands, whereas per-band (per-channel) scaling restores resolution.

### Transfer Rubric

- **Strong:** Recommends switching from per-tensor to per-channel or per-group scaling (and optionally clipping extreme outliers via MSE/KL calibration) so each band gets its own tight quantization range.
- **Partial:** Identifies that loud bands are distorting the scale of quiet bands, without naming per-channel/per-group granularity or clipping calibration.
- **Misconception:** Concludes 4-bit integers are fundamentally too small for audio filters and insists on keeping 16-bit floats everywhere.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Affine Linear Quantization (r = S(q - Z))** | Mapping continuous numbers onto evenly spaced integer ticks using a scale S and zero-point Z |
| **Per-Channel / Per-Group Granularity** | Giving each row or small group of numbers its own fitted ruler so outliers do not crush neighbors |
| **Quantization-Aware Training (QAT & STE)** | Simulating rounding during training so weights adjust to survive low-bit ticks |

### Evidence Boundaries

- **Boundaries:** Lectures 5 and 6 derive integer-only linear arithmetic, granularity trade-offs, PTQ calibration, QAT, and HAQ mixed precision; outlier MSE reduction is verified in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec05 Slides 12-62: Floating-Point Formats, K-Means Quantization, Linear Quantization & MatMul
  - Lec06 Slides 10-77: PTQ Granularity, Dynamic Range (Min-Max/KL/MSE), QAT, Binary/Ternary, HAQ Mixed-Precision
