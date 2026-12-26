# Efficient AI Computing from First Principles

> Moving numbers across memory wires costs far more time and power than doing math; efficient AI shrinks data in regular shapes real chips speed up.

## Live Links

| Resource | Link |
| --- | --- |
| **Live Site** | [https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/](https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/) |
| **Whitepaper** | [https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/whitepaper.html](https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/whitepaper.html) |
| **Keynote Deck** | [https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/deck.html](https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/deck.html) |
| **10-Site Interactive Explorer** | [https://mehtama1234.github.io/frontier-signal-atlas/constellation.html](https://mehtama1234.github.io/frontier-signal-atlas/constellation.html) |
| **Source Markdown** | [content/first-principles-canonical.md](content/first-principles-canonical.md) |

## Start Here (Zero Background Needed)

**Five Plain Steps Explain How Efficient AI Runs Fast on Real Chips**

- **Core Question:** Why does cutting half the math steps in a neural network often fail to speed up real hardware at all?

Modern AI chips run trillions of math steps every second, yet their main memory wires carry data much more slowly. While writing text for one user, a chip's math units sit nearly idle waiting for model weights to arrive from main memory. Cutting raw math counts without cutting memory traffic misses the real choke point.

This guide builds fast, lean AI in five plain steps. Step 1 checks whether memory wires or math speed limit your target chip. Step 2 removes weights only in regular blocks the chip can skip cleanly. Step 3 shrinks number precision while protecting rare giant spikes. Step 4 compresses saved word history and image patches so big inputs fit on real chips. Step 5 spreads training memory across many chips and separates long prompts from live replies.

> **Core Takeaway:** Count bytes moved across memory wires first; real speed comes from chip-aligned shrinking, never raw math counts alone.

## Chapter Map (First-Principles Questions & Core Takeaways)

| # | Chapter | Why-Question | Takeaway |
| --- | --- | --- | --- |
| 01 | Five Plain Steps Explain How Efficient AI Runs Fast on Real Chips | Why does cutting half the math steps in a neural network often fail to speed up real hardware at all? | Count bytes moved across memory wires first; real speed comes from chip-aligned shrinking, never raw math counts alone. |
| 02 | Working Inside Fast Local Chip Memory Cuts Slow Off-Chip Traffic Sharply | Why does keeping intermediate attention scores inside tiny fast on-chip memory speed up chips sharply without removing a single math step? | Keep temporary work inside tiny fast local chip memory; skipping slow memory trips beats shaving math steps. |
| 03 | Regular Zero Patterns Speed Up Chips While Random Weight Removal Slows Them Down | Why does deleting half the weights at random often make a neural network take more memory and run slower on a real chip? | Remove weights only in regular shapes your target chip can skip natively; random scattered zeros waste memory on location tags. |
| 04 | Small-Group 4-Bit Scaling Protects Normal Weights From Rare Giant Spikes | Why does one single giant weight inside a layer ruin 4-bit accuracy for thousands of normal weights sitting next to it? | Use small per-group scales for 4-bit weights so rare giant numbers never crush the accuracy of normal neighbors. |
| 05 | Patch-by-Patch Running Fits Vision Models Inside Tiny Sensor Chips | Why do early layers of an image model crash tiny edge chips even when the model file easily fits in storage? | Run early image layers patch by patch to stay inside tiny edge memory, and share weights across diverse devices. |
| 06 | Balancing Number Spikes and Paging Saved History Cut Serving Cost Together | Why do language models break under simple 4-bit activation rounding, and why do fixed-size history blocks waste over half of server memory? | Balance activation spikes mathematically before rounding, and page saved word history dynamically so many users share every gigabyte. |
| 07 | Freezing 4-Bit Base Weights With Tiny Adapters Fits Custom Training on One Card | Why does retraining a large language model normally take an eight-chip server, and how can tiny side adapters run it on one workstation card? | Freeze 4-bit base weights and train tiny side adapters whenever your task stays close to what the base model already knows. |
| 08 | Pinning Opening Words and Splitting Head Jobs Slashes Long-Document Memory | Why does dropping the very first few words of a long conversation break language model quality even when those opening words look unimportant? | Pin opening anchor words and spend full long-document memory strictly on lookup heads. |
| 09 | Stronger Image Compression and Linear Attention Break Slow High-Resolution Vision | Why do high-detail image models slow down sixteen times faster whenever picture width doubles, and how do newer vision designs break that wall? | Shrink visual patch counts early, use linear attention on large maps, and generate images from coarse to fine instead of pixel by pixel. |
| 10 | Soft Teacher Scores Teach Small Models Hidden Structure at Zero Serving Cost | Why does a small student model learn far better from a large teacher's softened probability scores than from plain right-or-wrong answer labels? | Train small deployment models on soft teacher scores and training-only width so shipping speed stays fast and lean. |
| 11 | Splitting Training Memory Across Chips and Deep Pipelines Scales Big Training Cleanly | Why does copying a huge model onto dozens of server chips fail right away, and how do memory splitting and small chunks keep clusters busy? | Split duplicate training memory across chips, balance network links with peer rings, and feed enough chunks to keep every stage busy. |
| 12 | Separating Long Prompts From Live Replies and 4-Bit Laptop Weights Close Cloud-to-Edge Speed | Why does mixing long prompt reading and live word-by-word replies on the same chip cause choppy waits, and how do 4-bit weights make laptops fast? | Separate heavy prompt reading from live replies in the cloud, and use 4-bit weights to run fast private AI directly on laptops. |
| 13 | Chip-Aligned Compression Will Move Everyday AI Onto Private Local Devices Through 2031 | Why will chip-aligned shrinking bring bigger cost and privacy wins than simply building larger cloud clusters over the next five years? | Shape models directly around the chip's memory layers — real efficiency is what makes private local AI possible. |

## Signal-Desk Constellation (All 10 Live Sites)

| # | Guide | Live Site |
| --- | --- | --- |
| 01 | AI for Systems Unified | [https://mehtama1234.github.io/ai-for-systems-unified-concepts-research/](https://mehtama1234.github.io/ai-for-systems-unified-concepts-research/) |
| 02 | Oxford AI, Cognition and Society | [https://mehtama1234.github.io/oxford-aics-ai-cognition-society-concepts-research/](https://mehtama1234.github.io/oxford-aics-ai-cognition-society-concepts-research/) |
| 03 | Reinforcement Learning from First Principles | [https://mehtama1234.github.io/rl-first-principles/](https://mehtama1234.github.io/rl-first-principles/) |
| 04 | Language Model Architecture and Verifiable Reasoning | [https://mehtama1234.github.io/llm-architecture-and-reasoning-concepts-research/](https://mehtama1234.github.io/llm-architecture-and-reasoning-concepts-research/) |
| 05 | **Efficient AI Computing from First Principles (this guide)** | [https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/](https://mehtama1234.github.io/mit-65940-efficient-ai-concepts-research/) |
| 06 | Agentic Engineering and Harness Verification | [https://mehtama1234.github.io/agentic-engineering-and-harness-verification-concepts-research/](https://mehtama1234.github.io/agentic-engineering-and-harness-verification-concepts-research/) |
| 07 | AI for Biology, Virtual Cells and Drug Discovery | [https://mehtama1234.github.io/ai-for-biology-virtual-cells-and-drug-discovery-concepts-research/](https://mehtama1234.github.io/ai-for-biology-virtual-cells-and-drug-discovery-concepts-research/) |
| 08 | World Models and Physical AI from First Principles | [https://mehtama1234.github.io/upenn-cis6280-world-models-concepts-research/](https://mehtama1234.github.io/upenn-cis6280-world-models-concepts-research/) |
| 09 | 40 AI-for-Science Startups ($23.14B): Plain-English Market Guide | [https://mehtama1234.github.io/ai-for-rd-40-startups/](https://mehtama1234.github.io/ai-for-rd-40-startups/) |
| 10 | Signal Atlas: Generating Drafts Is Getting Cheap; Outside Checking Now Builds Lasting Value | [https://mehtama1234.github.io/frontier-signal-atlas/](https://mehtama1234.github.io/frontier-signal-atlas/) |

---

> **Review Gate:** `review_status: "draft_awaiting_meaning_review"` | `claims_allowed: false` | **Anchor:** Efficient Deep Learning Computing (Song Han, MIT)
