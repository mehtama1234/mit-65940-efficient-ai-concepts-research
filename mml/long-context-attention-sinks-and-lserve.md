# How can a language model read book-length inputs without storing and rescanning every word in every head?

> **Status:** `draft_awaiting_meaning_review` · `claims_allowed: false` · **Everyday words:** head, cover, recent, search, memory, skip

## Layer 1 — Everyday Puzzle & Plain Answer
**Puzzle:** Why does a simple sliding window turn infinite chat into gibberish, and how do attention sinks and split heads fix long-context serving?

In long documents, most attention heads only watch the opening cover words and recent lines, while just a few search heads hunt through distant pages. Dropping the cover words breaks softmax balance and creates gibberish. Keeping cover tokens plus recent lines in local heads lets them skip old pages and slash memory, unless every head must cross-reference distant words at once.

## 5-Rung Why-Ladder (Fundamental Limit: `waiting_or_movement`)
1. **What changed:** Preserving initial attention-sink tokens alongside a sliding window (StreamingLLM), separating retrieval heads from streaming heads (DuoAttention), and paging block-sparse long-context KV caches hierarchically (LServe).
2. **Why it helps:** Retaining opening sink tokens stabilizes softmax probability normalization for infinite streams, while restricting non-retrieval heads to sink-plus-window slashes KV memory and attention traffic without hurting long-range retrieval.
3. **Why that matters:** Full dense attention over 100k+ tokens forces every single head to store and haul gigabytes of KV cache on every generated token, hitting an insurmountable memory-bandwidth wall.
4. **Simple picture:** Picture a research team reading a 1,000-page binder: two archivists keep the full indexed archive while everyone else only keeps the cover page and the last two pages on their desk.
5. **What would disprove it:** If compressing streaming heads to sink-plus-window causes needle-in-a-haystack recall to collapse even when retrieval heads retain full KV history, then attention head roles are not separable.

## Layer 2 — Familiar Example, Break Point & Transfer Check
- **Familiar situation:** Keeping a book's table of contents and current chapter open on your desk while only one dedicated fact-checker opens the distant archive box.
- **Where the analogy breaks:** Human readers decide consciously who checks the archive, whereas DuoAttention learns continuous gate weights on calibration data to classify each head as retrieval or streaming.
- **Boundary / counterexample:** If a workload forces every attention head simultaneously to cross-reference arbitrary distant tokens, compressing any head into a local window will degrade recall.
- **Transfer puzzle:** A live voice support agent runs continuously for hours using a 4,096-token sliding window that drops the oldest tokens; after turn 50, outputs degrade into gibberish. *Predict why dropping the very first tokens caused gibberish and name the minimal change that stabilizes infinite streaming.*
  - *Strong answer:* Explains softmax attention sinks (evicting initial tokens removes the anchor absorbing excess softmax mass) and proposes keeping the first ~4 sink tokens pinned alongside the sliding window (StreamingLLM / DuoAttention).
  - *Common misconception:* Blames positional embeddings alone or assumes the only fix is buying a larger GPU to hold the entire multi-hour transcript.

## Layer 3 — Technical Names & Provenance
- **Technical names:** **Attention Sinks (StreamingLLM)** (Opening cover tokens kept permanently so softmax has a stable anchor), **DuoAttention (Retrieval vs. Streaming Heads)** (Splitting heads so only search heads keep full history while local heads keep cover plus recent words), **LServe Hierarchical Paging** (Unified block-sparse paging that accelerates both long prefill and decode)
- **Source:** `research/deep-surveys/long-context-attention-sinks-and-lserve.md` (SHA-256: `9860ba57a2e38c19…`)
- **What proof does not establish:** Lecture 15 covers LongLoRA, StreamingLLM, DuoAttention, and LServe; the exact minimum retrieval-head ratio varies across model families and needle-in-a-haystack depths.
