# 3D Distributed Training Parallelism (DP, TP, PP, ZeRO) & Communication Overlap

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:distributed-parallelism-dp-tp-pp-zero`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-19.txt`
- **SHA-256:** `9354f731879f050f295297cec4f93ab012c615e39bbd40d0e18593c72f6d4959`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Combining Data Parallelism (with ZeRO/FSDP state sharding), Tensor Parallelism (within fast intra-node NVLink), Pipeline Parallelism (across nodes with microbatching), and Ring/Recursive-Halving All-Reduce.
2. **Why it helps:** Placing high-frequency Tensor Parallelism on fast intra-node links, sharding redundant optimizer states with ZeRO, and feeding many microbatches into Pipeline Parallelism shrinks both network stalls and idle pipeline bubbles.
3. **Why that matters (`feedback_or_delay` limit):** Splitting one giant model across hundreds of GPUs turns inter-chip synchronization delay and pipeline wait bubbles into the dominant bottleneck whenever communication outruns local compute.
4. **Simple picture:** Picture an assembly line across two buildings: workers at the same table can hand parts back and forth every second, but shipping across the street only pays off if you send full crates in steady waves so nobody sits idle.
5. **Disproof test:** If placing Tensor Parallelism across slow Ethernet nodes achieves the same scaling efficiency as keeping it inside an NVLink node, then interconnect synchronization delay is not governing parallelism placement.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `split`, `wire`, `bubble`, `wave`, `copies`, `wait`
- **Question & purpose:** When a model is too big for one GPU, how do you split training across many chips without spending all your time waiting on network wires?
- **Plain answer:** Splitting one giant model across chips means every chip must send updates over wires before moving on. Plain data copies waste memory, while naive stage splits leave chips sitting in an empty wait bubble. Sharding extra copies, matching split style to wire speed, and sending steady small waves keeps every chip busy.
- **Answer-changing condition:** If the entire model and its optimizer states already fit on one GPU with a large batch, multi-GPU model splitting adds pure wire delay with zero benefit.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Running a restaurant kitchen where prep, grill, and plating stations stay busy only when orders flow in a continuous wave rather than cooking one full table before starting the next.
- **What the analogy does NOT preserve:** Kitchen stations only pass food forward, whereas neural network training must also pass backward gradients in reverse order, creating a two-way pipeline schedule (like 1F1B) and weight-sync barriers.
- **Unfamiliar transfer puzzle:** A team trains a 70B model across 8 servers (8 GPUs per server, fast NVLink inside each server, slower Ethernet between servers). They put 8-way Tensor Parallelism across the 8 servers and training crawls. How should they remap DP, TP, and PP?
- **Same mechanism:** Both cases hit feedback_or_delay and waiting_or_movement: Tensor Parallelism syncs every layer and belongs inside fast intra-node NVLink, while Pipeline Parallelism (with enough microbatches) and ZeRO/DP tolerate slower inter-node links.

### Transfer Rubric

- **Strong:** Moves 8-way Tensor Parallelism inside each 8-GPU NVLink server, uses Pipeline Parallelism (with microbatch count m >> p to shrink the (p-1)/(m+p-1) bubble) and/or ZeRO/FSDP Data Parallelism across the 8 servers, overlapping communication with compute.
- **Partial:** Recognizes that Tensor Parallelism needs fast intra-node links and suggests switching it inside nodes, without addressing pipeline bubble size or ZeRO state sharding.
- **Misconception:** Assumes adding more microbatches fixes Tensor Parallelism over slow Ethernet or tries to run pure unsharded Data Parallelism for a 70B model on 80 GB GPUs.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Tensor Parallelism (TP)** | Splitting individual layers across chips on fast local wires inside one server |
| **Pipeline Parallelism (PP) & Bubble Fraction (p-1)/(m+p-1)** | Splitting sequential stages across servers and feeding many small waves to shrink idle wait bubbles |
| **ZeRO-1/2/3 & FSDP** | Sharding optimizer states, gradients, and weights across data-parallel chips instead of holding redundant copies |

### Evidence Boundaries

- **Boundaries:** Lecture 19 covers DP, TP, PP, Sequence Parallelism, collective communication (PS vs Ring/Recursive Halving All-Reduce), and ZeRO/FSDP; pipeline bubble scaling is verified in experiments/run_all.py.
- **Verification script:** `experiments/run_all.py`
- **Source spans:**
  - Lec19 Slides 11-75: Pipeline Parallelism, Sequence Parallelism, Parameter Server vs Recursive Halving All-Reduce, ZeRO-1/2/3 and FSDP
