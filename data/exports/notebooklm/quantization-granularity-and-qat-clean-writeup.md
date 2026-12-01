# How can shrinking 32-bit decimals down to 4-bit whole numbers keep a model's answers intact? — Clean Companion Writeup

> **Domain:** `mit-65940-efficient-ai-concepts-research` · **Fundamental Limit:** `information` · **Status:** `draft_awaiting_meaning_review`

## 1. Plain-Language Takeaway
**Puzzle:** Why does naive low-bit rounding ruin a neural network, and how do smaller rulers and calibration save it?

Quantizing swaps fine decimals for a tiny ruler with only a few evenly spaced ticks. One huge outlier stretches the whole ruler so small numbers round to zero and vanish. Giving each small group its own fitted ruler keeps enough ticks where numbers live, unless every layer is already flat with no outliers.

## 2. 5-Rung Why-Ladder
1. **What changed:** Mapping continuous FP32 weights and activations onto low-bit integers (`r = S(q - Z)`) with per-channel/per-group scaling, MSE/KL clipping calibration, Quantization-Aware Training (STE), and mixed-precision HAQ.
2. **Why it helps:** Giving each channel or small group its own scale prevents one extreme outlier from inflating the rounding step across the entire tensor, while QAT lets weights adapt around rounding noise.
3. **Why that matters:** Each dropped bit halves the number of discrete buckets, so a single oversized range wastes nearly all integer levels and erases signal information.
4. **Simple picture:** Picture measuring an ant and a skyscraper with one ruler that only has sixteen tick marks: one shared ruler rounds the ant to zero, whereas giving each its own ruler preserves both.
5. **What would disprove it:** If per-tensor 4-bit quantization matches per-group 4-bit quantization error on tensors containing 50x channel outliers, then dynamic-range stretching is not causing accuracy loss.

## 3. Analogy & Where It Breaks
- **Familiar example:** Storing both room temperature and human height on a 16-level dial by giving each measurement its own tight min-max range instead of one giant shared scale.
- **Where it breaks:** Unrelated measurements never get multiplied together, whereas quantized layers must rescale integer dot products back into matched units inside fused integer kernels.

## 4. Active-Recall Transfer Check
- **Scenario:** An audio team quantizes 128 frequency filter bands to 4 bits using one global max value across all bands, and quiet bands turn into dead silence.
- **Question:** *Predict why global 4-bit scaling silenced the quiet bands and name the change that restores them without adding bits per weight.*
- **Strong answer:** Identifies that loud bands stretched the shared global scale so quiet bands rounded to zero; recommends per-band (per-channel) or per-group scaling plus MSE/KL calibration.
- **Common misconception:** Concludes 4-bit integers are fundamentally unusable for audio filters and keeps 16-bit floats everywhere.
