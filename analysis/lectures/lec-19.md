# Lecture 19: Distributed Training (Part I): Parallelism & Collective Comm

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `distributed_training_and_production_serving`
- **Linked Why-Ladder Packets:** [`distributed-parallelism-dp-tp-pp-zero`](../why-ladder/distributed-parallelism-dp-tp-pp-zero.md)
- **Official Video:** https://www.youtube.com/watch?v=pU6l6sDQ_SA
- **Pinned Slide Text:** `raw-material/slides/text/lec-19.txt` (103 slides, SHA-256 `9354f731879f050f…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Data, Tensor, Pipeline, and Sequence Parallelism; Parameter Server vs. Ring and Recursive-Halving All-Reduce; and ZeRO-1/2/3 & FSDP memory-state sharding.

## Inspected Slide Milestones

- Distributed Training
- 0 1 2 3 4 5 6 7 8 9
- Distributed Training is Necessary
- Parallelization Methods in Distributed Training
- Pipeline Parallelism
- GPU 2
- Parameter
- Communication Primitives
- Naive All-Reduce Implementation - Sequential
- Naive All-Reduce Implementation - Parallel Reduce
- Recursive Halving All Reduce
- Pipeline Parallelism Workflow

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
