# Long-Context Attention Sinks, Streaming & Unified Serving (LServe)

> **Review status:** `draft_awaiting_meaning_review` | **Claims allowed:** `false`

## Provenance

- **Packet ID:** `course_concept:long-context-sparse-attention-lserve`
- **Kind:** `course_concept`
- **Source:** `raw-material/slides/text/lec-15.txt`
- **SHA-256:** `df710c2fff02b3f3e06f9c93fb97d4177a3cdb5d8d321f873b5b35548b59e5b4`
- **Inspection scope:** `selected_sections_read`

## 5-Rung Why-Ladder

1. **What changed:** Separating attention heads into retrieval heads vs. streaming heads (DuoAttention), preserving initial attention-sink tokens (StreamingLLM), and paging sparse long-context KV blocks hierarchically (LServe).
2. **Why it helps:** Only a small subset of retrieval heads truly need full history; letting streaming heads keep just initial sink tokens plus a local sliding window cuts KV memory and attention traffic dramatically while keeping retrieval intact.
3. **Why that matters (`waiting_or_movement` limit):** Full dense attention over 100k+ tokens forces every single head to store and scan gigabytes of KV cache on every generated token, hitting an insurmountable memory-bandwidth wall.
4. **Simple picture:** Picture a research team reading a 1,000-page file: instead of forcing every person to carry all 1,000 pages everywhere, two archivists keep the full index while everyone else only keeps the cover page and the last two pages.
5. **Disproof test:** If compressing streaming heads to sink-plus-window causes needle-in-a-haystack recall to drop to near zero even when retrieval heads retain full KV history, then attention roles are not separable across heads.

## MML Layer 1 — Everyday Words First

- **Everyday words:** `head`, `cover`, `recent`, `search`, `memory`, `skip`
- **Question & purpose:** How can a language model read book-length inputs without storing and rescanning every word in every head?
- **Plain answer:** In a long document, most attention heads only look at the opening cover words and the most recent lines. Only a small fraction of search heads actually hunt through the distant past. Letting local heads skip old pages slashes memory and reading time while keeping long-range recall sharp.
- **Answer-changing condition:** If a task forces every single head to cross-reference random distant tokens simultaneously, skipping old pages in any head will hurt recall.

## MML Layer 2 — Analogy, Boundary & Transfer

- **Familiar situation:** Keeping a book's table of contents and current chapter open on your desk while only a dedicated fact-checker opens the archive box.
- **What the analogy does NOT preserve:** Humans decide consciously who checks the archive, whereas DuoAttention learns continuous gate weights on calibration data to classify each head as retrieval or streaming.
- **Unfamiliar transfer puzzle:** A live customer-support voice agent runs for hours without restarting. A naive sliding window that drops the very first tokens causes output gibberish after turn 50. Why did dropping the start break it, and what fixes infinite streaming?
- **Same mechanism:** Both cases hit waiting_or_movement and softmax normalization: initial tokens act as 'attention sinks' absorbing excess softmax mass, so retaining a few sink tokens plus a recent window (StreamingLLM) stabilizes infinite context.

### Transfer Rubric

- **Strong:** Identifies the attention-sink phenomenon (softmax requires probabilities to sum to 1, dumping excess score onto initial tokens) and proposes keeping the first few sink tokens alongside the sliding window (StreamingLLM / DuoAttention).
- **Partial:** Notes that dropping the beginning of the prompt breaks the model and suggests keeping the system prompt pinned, without explaining softmax attention sinks.
- **Misconception:** Assumes the model simply ran out of positional embeddings and needs a larger GPU to hold the entire multi-hour transcript.

## MML Layer 3 — Precise Terms & Evidence

| Formal term | Everyday anchor |
|---|---|
| **Attention Sinks (StreamingLLM)** | Opening cover tokens kept permanently in memory so softmax attention has a stable place to dump unused weight |
| **DuoAttention (Retrieval vs. Streaming Heads)** | Splitting heads so only search heads keep full history while local heads keep sink plus recent words |
| **LServe (Unified Long-Context Serving)** | A unified system combining hierarchical paging and block-sparse attention to accelerate both prefill and decode |

### Evidence Boundaries

- **Boundaries:** Lecture 15 covers LongLoRA, StreamingLLM, DuoAttention, and LServe unified long-context serving; exact retrieval-head ratio varies by model family.
- **Verification script:** `none`
- **Source spans:**
  - Lec15 Slides 9-78: LongLoRA, Needle In A Haystack, StreamingLLM, DuoAttention, Hierarchical Paging System (LServe)
