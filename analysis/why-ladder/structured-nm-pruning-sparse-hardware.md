# Unstructured vs. Structured N:M Pruning & Sparse Hardware PEs

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:structured-nm-pruning-sparse-hardware`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-04.txt`
- **SHA-256:** `7c332be00382da419c14618bc60e11165d69502c7a31265fa8b48e481ab4026e`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Shifting from fine-grained unstructured pruning (dropping arbitrary individual weights) to structured channel pruning and hardware-aligned N:M (2:4) sparsity paired with compressed sparse hardware units.
2. **Why it helps:** Enforcing a fixed pattern like two non-zero weights in every group of four lets tensor cores pack values with tiny 2-bit masks and stream dense contiguous rows without pointer chasing.
3. **Why that matters (`waiting_or_movement` limit):** Randomly scattered zeros force hardware to store heavy index pointers and make irregular memory fetches, so 50% unstructured pruning often runs slower than a dense matrix multiply.
4. **Simple picture:** Picture a bus with half its seats empty at random versus dropping every second bus completely: random empty seats still force the driver to drive the whole heavy bus down the road.
5. **Disproof test:** If a standard GPU executes a 50% randomly pruned matrix faster than a 2:4 structured matrix of the same size without custom sparse hardware, then irregular memory indexing is not the limiting penalty.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `zero`, `pattern`, `skip`, `map`, `row`, `fast`
- **Question & purpose:** Why can deleting half the weights in a neural network fail to make it run any faster on a GPU?
- **Plain answer:** Deleting weights at random leaves zeros scattered all over the table. To skip those zeros, the chip must read a bulky map of where each real number hides, breaking fast row reads. Keeping a neat repeating pattern lets the chip skip zeros cleanly and stay fast.
- **Answer-changing condition:** If you build custom sparse hardware that decodes compressed columns directly, or reach extreme sparsity above 90%, unstructured skipping can recover real speed.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Reading a book where random words are whited out versus tearing out whole unnecessary chapters: skipping random blank spots barely saves page-turning time.
- **What the analogy does NOT preserve:** Human eyes skip blank words effortlessly, whereas SIMD GPU warps execute in lockstep and stall an entire lane group if even one thread still has a non-zero weight.
- **Unfamiliar transfer puzzle:** An edge team prunes 60% of individual weights in a speech model and confirms accuracy holds, yet mobile inference speed drops by 8%. What pruning change fixes the wall-clock time?
- **Same mechanism:** Both cases hit waiting_or_movement: irregular sparsity destroys contiguous memory coalescing and adds index metadata unless constrained to structured channels or N:M blocks.

### Transfer Rubric

- **Strong:** Explains that irregular 60% sparsity adds index lookup overhead and breaks SIMD vectorization; recommends structured channel/filter pruning or hardware-supported 2:4 N:M sparsity.
- **Partial:** Notes that unstructured pruning is hard for hardware to accelerate, without specifying structured channel or N:M patterns or the index/coalescing cause.
- **Misconception:** Recommends pruning even more random weights to 70% assuming the speedup will automatically appear once fewer multiplications remain.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **N:M Structured Sparsity (2:4)** | A neat repeating pattern keeping at most N non-zero numbers in every block of M |
| **Channel / Coarse-Grained Pruning** | Removing whole rows or columns so the remaining table stays completely dense |
| **Compressed Sparse Column (CSC) Index Overhead** | The bulky pointer map needed to locate scattered non-zero weights |

### Evidence Boundaries

- **Boundaries:** Lectures 3 and 4 cover pruning granularities, sensitivity analysis (AMC/NetAdapt), and hardware sparsity engines (EIE, 2:4 MMA, TorchSparse); local speedup trade-off is modeled in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec03 Slides 26-46: Pruning at Different Granularities (fine-grained, pattern, vector, kernel, channel)
  - Lec04 Slides 64-109: System & Hardware Support for Sparsity, EIE, sparse MMA, weight-stationary execution
