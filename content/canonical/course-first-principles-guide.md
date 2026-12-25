---
course: mit-65940-efficient-ai-concepts-research
fundamental_limit: waiting_or_movement
review_status: draft_awaiting_meaning_review
claims_allowed: false
---

# Efficient AI & Hardware Co-Design From First Principles

> Making AI fast and affordable is rarely about buying bigger chips; it is about moving fewer bytes, trimming redundant weights, and designing models and chip memory together.

## Shrinking Data Movement Beats Chasing Peak Chip Math
<!-- section:core -->
*Hauling billions of high-precision weights across wires burns far more time and power than multiplying compact numbers inside fast local memory.*

**The Question:** Why can a carefully compressed model run four to ten times faster on the exact same phone or server chip with almost no drop in real answer quality?

Most AI models store every internal number in bulky formats and read huge tables repeatedly from slow main memory. On tiny edge devices and massive server clusters alike, moving bytes across wires and launching thousands of tiny chip tasks dominates both waiting time and battery drain. Storing weights in compact 4-bit or 8-bit numbers, pruning empty connections, fusing adjacent math steps so intermediate results stay inside fast local memory, and splitting work cleanly across chips removes the real bottleneck.

## Five Whys: From Slow, Costly AI Down to Memory and Wire Physics
<!-- section:whys -->
*Five steps from high serving bills and drained batteries down to hardware wire limits.*

1. **Why do modern AI models run slowly even on chips capable of trillions of math steps per second?**
   The math units finish their calculations almost instantly and then sit idle waiting for stored weights and intermediate maps to arrive from main memory.
2. **Why does shrinking stored numbers from 16 bits down to 4 bits speed up replies so dramatically?**
   Cutting each stored weight to one-quarter its size lets four times as many weights cross the exact same memory wire every second.
3. **Why does fusing consecutive math steps into one pass save both time and memory?**
   Writing temporary results out to main memory and reading them right back wastes two slow trips; keeping them inside tiny fast on-chip memory eliminates both trips.
4. **Why must model architecture and hardware layout be designed together?**
   A model with fewer raw math operations can still run slower on real silicon if its memory access pattern scatters reads or leaves parallel lanes half-empty.
5. **What hard limit sits at the bottom?**
   Moving electrical bits across physical wires costs far more time and energy than doing local arithmetic; efficiency comes from minimizing bytes moved per useful answer.

## Where Compression and Co-Design Work — and Where They Stop
<!-- section:boundary -->
*The exact limits of low-bit weights, pruning, and hardware-aware design.*

- **What Works Today:** Compact 4-bit and 8-bit weight storage, fused memory-aware attention loops, patch-by-patch execution on small edge chips, and overlapped multi-chip communication.
- **Physical Reality:** Reading one number from off-chip main memory consumes orders of magnitude more energy than multiplying two numbers already sitting inside on-chip registers.
- **Where This Rule Stops:** Pushing weights below 2 to 3 bits without careful outlier protection erases fine distinctions, and heavy pruning without hardware-friendly block structure yields zero real speedup on parallel chips.
- **What Would Prove This Wrong:** If shrinking model weights to 4 bits and fusing memory passes failed to reduce single-user latency or energy per answer on real chips, data movement would not be the dominant limit.

*Draft under human review.*
