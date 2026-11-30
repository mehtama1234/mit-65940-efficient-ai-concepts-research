# Paged KV-Cache, Block Mapping & Continuous Batching in LLM Serving

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:paged-kv-cache-and-serving-memory`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-13.txt`
- **SHA-256:** `0b624a981a9bcd015184544f4322875dea480b8b6038bef89f5770690ac48c76`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Managing LLM key-value caches in small fixed-size non-contiguous memory blocks via a block table (PagedAttention) combined with iteration-level continuous batching instead of static contiguous max-length buffers.
2. **Why it helps:** Allocating KV blocks on demand eliminates 60%+ internal fragmentation from worst-case max-length reservations and lets parallel prompts share identical prefix blocks copy-on-write.
3. **Why that matters (`waiting_or_movement` limit):** During autoregressive decoding, GPU throughput is capped by how many active requests fit in HBM memory at once; wasting half of HBM on empty reserved slots directly throttles serving capacity.
4. **Simple picture:** Picture a hotel that used to block off an entire 30-day wing for every guest just in case they stayed a month, switching to assigning one open room per night from a shared desk ledger.
5. **Disproof test:** If every user request in a serving workload always generates the exact same fixed maximum token count with no shared prompts, then contiguous pre-allocation has zero fragmentation waste over PagedAttention.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `slot`, `empty`, `block`, `share`, `room`, `fit`
- **Question & purpose:** Why does serving many chat users at once run out of GPU memory long before the chip's math units are full?
- **Plain answer:** Each chat builds a growing memory note, but nobody knows its final length ahead of time. Reserving one giant empty slot per user wastes most of the chip's memory room. Breaking notes into small blocks lets you fill empty gaps, share common starts, and fit far more users.
- **Answer-changing condition:** If every request has a known tiny fixed length and zero shared prompts, static slots waste almost no room and block tables add small overhead.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Storing files on a hard drive in scattered 4 KB pages tracked by an index table instead of forcing every new document to claim a continuous 100 MB strip.
- **What the analogy does NOT preserve:** Hard drive pages are read sequentially by the OS, whereas GPU attention kernels must gather scattered KV blocks in parallel inside fused CUDA kernels with low latency.
- **Unfamiliar transfer puzzle:** A code-assistant service serves 1,000 developers who all share the same 8,000-token system instructions and repo header, with replies ranging from 20 to 1,500 tokens. GPU memory is 95% full at batch size 12. What two KV-memory changes multiply concurrent capacity?
- **Same mechanism:** Both cases hit waiting_or_movement / memory capacity: paged block allocation removes length-reservation waste, and prefix block sharing stores the 8,000-token header once across all developers.

### Transfer Rubric

- **Strong:** Recommends PagedAttention (allocating KV memory in small fixed blocks on demand to eliminate max-length fragmentation) plus prefix caching/copy-on-write block sharing so the shared 8k-token header is stored once.
- **Partial:** Suggests caching the shared prompt or using dynamic batching, without explaining non-contiguous block paging to eliminate internal fragmentation.
- **Misconception:** Assumes buying a GPU with faster FLOPs (same memory size) will let more concurrent developers fit in memory.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **PagedAttention (Virtual KV Block Table)** | Splitting growing memory notes into small fixed blocks scattered across free memory room |
| **Prefix Sharing (Copy-on-Write KV Blocks)** | Letting multiple requests point to one shared copy of identical starting prompt blocks |
| **Continuous (Iteration-Level) Batching** | Swapping finished requests out and new ones in at every token step instead of waiting for the longest reply |

### Evidence Boundaries

- **Boundaries:** Lecture 13 details KV-cache paging, block mapping, and prefix sharing; fragmentation reduction (from ~64% to <1% waste) is simulated in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec12 Slides 49-60: KV Cache Optimizations, Multi-Query Attention
  - Lec13 Slides & Video: LLM Deployment Techniques, Paged KV-Cache block mapping & parallel sampling prefix sharing
