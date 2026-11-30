# Knowledge Distillation & Dark-Knowledge Capacity Transfer

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:knowledge-distillation-capacity-transfer`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-09.txt`
- **SHA-256:** `0d3e731c48702e05256a6ae337592d31aa9f0cb19e658062e33559e38892da64`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Training a compact student network to match a large teacher's softened class scores and intermediate features (and augmenting tiny models with NetAug) instead of fitting hard one-hot labels alone.
2. **Why it helps:** Soft teacher scores expose which wrong classes are close cousins of the true class on every example, supplying rich gradient signal per sample that hard 0-or-1 labels erase.
3. **Why that matters (`sample_support` limit):** A small model trained only on hard labels lacks enough fine-grained supervision per example to separate close boundaries, hitting a sample-support ceiling.
4. **Simple picture:** Picture learning bird spotting from a flashcard that only says 'hawk' versus an expert who says '90% hawk, 9% falcon, 0% penguin' so you immediately learn which features separate close look-alikes.
5. **Disproof test:** If a student trained on softened teacher targets from a strong teacher achieves no higher test accuracy than the same student trained on hard one-hot labels with the same data budget, then soft-target dark knowledge is not adding supervision.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `guess`, `close`, `hint`, `label`, `small`, `learn`
- **Question & purpose:** Why can a tiny model learn much more from a big teacher's guesses than from the exact right answers alone?
- **Plain answer:** A hard answer label only tells a small model what is right and hides what is close. A big teacher's soft guess shows which near-miss choices look alike on each example. Those extra hints help the small model learn cleaner borders from the exact same data.
- **Answer-changing condition:** If the teacher is barely better than random or too huge for the student to mimic, its soft guesses add noise instead of helpful hints.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Studying from a graded exam with partial-credit notes explaining why choice B was almost right, instead of an answer key that only prints 'C'.
- **What the analogy does NOT preserve:** A human teacher writes verbal explanations, whereas knowledge distillation only passes numerical class scores or hidden feature maps scaled by a temperature knob.
- **Unfamiliar transfer puzzle:** A medical startup has only 4,000 labeled X-rays and must ship a tiny model on a handheld scanner. Training the tiny model directly on the 0/1 labels underfits badly. How does distillation help without collecting new scans?
- **Same mechanism:** Both cases hit sample_support: distilling from a large ensemble or foundation teacher extracts richer per-example similarity targets from the same 4,000 scans.

### Transfer Rubric

- **Strong:** Recommends training or using a large teacher ensemble to produce temperature-softened probabilities (and/or intermediate feature targets) for the 4,000 scans so the small scanner model gets richer per-sample supervision.
- **Partial:** Suggests using a bigger model to help train the small model, without explaining softened targets or why hard labels discard inter-class similarity.
- **Misconception:** Assumes distillation compresses the teacher's weights directly by deleting layers rather than transferring behavior through soft targets.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Temperature-Scaled Soft Logits (Dark Knowledge)** | Softened teacher guesses that reveal which wrong classes are close cousins |
| **Feature-Based / Logit-Based Distillation** | Matching either the teacher's final guesses or its intermediate internal representations |
| **NetAug (Network Augmentation)** | Putting a tiny model inside wider training subnetworks so it borrows extra capacity during training without adding test-time cost |

### Evidence Boundaries

- **Boundaries:** Lecture 9 covers logit/feature distillation across vision and LLMs plus NetAug for tiny models; exact temperature hyperparameters vary by task.
- **Verification script:** `none`
- **Source spans:**
  - Lec09 Slides 9-40: Intuition of Knowledge Distillation, What to Match, Self-Distillation
  - Lec09 Slides 41-81: KD for Detection, Segmentation, LLM/VLM, and NetAug
