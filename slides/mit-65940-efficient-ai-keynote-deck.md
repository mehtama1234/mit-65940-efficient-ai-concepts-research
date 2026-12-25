<!-- AUTO-GENERATED FROM content/first-principles-canonical.md — DO NOT EDIT BY HAND -->
# MIT 6.5940 Efficient AI Computing: First-Principles Canonical Reference — Keynote Slide Deck

> **Review Gate:** `review_status: "draft_awaiting_meaning_review"` | `claims_allowed: false` | **Anchor:** MIT 6.5940 TinyML and Efficient Deep Learning Computing (Song Han)

---

## Slide 01 · MIT 6.5940 Efficient AI Computing: First-Principles Canonical Reference

*How low-precision numbers, structured pruning, and hardware-aware kernels cut energy and latency. Every module below states what happens, why it works, why it breaks, and how to prove it wrong.*

- **Source of Truth:** `content/first-principles-canonical.md`
- **Scope:** 14 first-principles modules with verified local lab checks

<!-- Speaker Notes: Open by stating the core physical limit before showing any math or architecture names. -->

---

## Slide 02 · Five Plain Steps Explain How MIT 6.5940 Efficient AI Computing Works

*How low-precision numbers, structured pruning, and hardware-aware kernels cut energy and latency. Every module below states what happens, why it works, why it breaks, and how to prove it wrong.*

**Why-Question:** Why should someone with zero background start with physical limits instead of memorizing formulas in MIT 6.5940 Efficient AI Computing?

- **What happens:** Step 1 defines the real task. Step 2 measures the baseline. Step 3 changes one rule at a time. Step 4 checks where that rule breaks. Step 5 verifies the gain on unseen tests.
- **Why it works:** Everyday cause-and-effect steps reveal the exact mechanism before introducing technical names or equations.
- **Why it breaks:** Information limit: skipping plain mechanisms hides assumptions and causes teams to copy brittle recipes that fail outside demos.
- **Disproof test:** Ask a newcomer to explain why a module fails after reading only the five steps and check if they predict the lab outcome.
- **Verified proof:** [Lab Check] All 12 deterministic zero-GPU labs and 12 structured concept briefs in this repository pass automated verification.
- **Takeaway:** Start with the physical bottleneck and the disproof test before trusting any benchmark score.

<!-- Speaker Notes: Emphasize the takeaway: Start with the physical bottleneck and the disproof test before trusting any benchmark score. -->

---

## Slide 03 · Adding more GPUs often waste half the cluster on network waits, and how

*Copying a full model onto every GPU wastes memory on duplicate optimizer tables, while central servers clog as chip counts grow.*

**Why-Question:** Why does adding more GPUs often waste half the cluster on network waits, and how do ZeRO and 3D parallelism fix it?

- **What happens:** Shard optimizer states, gradients, and parameters across data-parallel ranks via ZeRO-1/2/3 or FSDP. Place per-layer Tensor Parallelism inside fast intra-node NVLink domains and Pipeline Parallelism across nodes.
- **Why it works:** Ring All-Reduce keeps per-GPU bandwidth constant as cluster size grows, ZeRO-3 divides 16P training bytes linearly by. N GPUs, NVLink TP hides per-layer sync latency, and high microbatch count m shrinks pipeline bubbles (p-1)/(m+p-1).
- **Why it breaks:** Feedback or delay limit (delayed or noisy signals let small errors compound before correction). If a model and its optimizer state already fit comfortably on one GPU.
- **Disproof test:** Objection: Doesn't ZeRO-3 add 50% more communication than standard DP? Yes, ZeRO-3 adds an extra All-Gather of weights in backward.
- **Verified proof:** [Lab Check] lab01_roofline_io_aware_gpu_execution measured ridge point flops per byte = 295.22; decode b1 utilization pct = 0.34. At B=1 decode, Tensor Core utilization sits at 0.34% (memory-bound), while SRAM-tiled FlashAttention cuts HBM traffic 17.0x at seq=4096.
- **Takeaway:** At B=1 decode, Tensor Core utilization sits at 0.34% (memory-bound), while SRAM-tiled FlashAttention cuts HBM traffic 17.0x at seq=4096.

<!-- Speaker Notes: Emphasize the takeaway: At B=1 decode, Tensor Core utilization sits at 0.34% (memory-bound), while SRAM-tiled FlashAttention cuts HBM traffic 17.0x at seq=4096. -->

---

## Slide 04 · High-resolution Vision Transformers choke on large images, and how do linear attention and

*Large images split into thousands of patches, so checking every patch pair explodes memory and time.*

**Why-Question:** Why do high-resolution Vision Transformers choke on large images, and how do linear attention and next-scale generation fix them?

- **What happens:** Replace softmax attention with ReLU linear attention (EfficientViT) paired with local depthwise convs for multi-scale detail. Prune redundant spatial tokens or windows dynamically (SparseViT) on dense high-resolution maps.
- **Why it works:** Associating φ(K)^T V first drops complexity from O(N^2 d) to O(N d^2) and removes hardware-slow softmax exponentials. VAR predicts whole resolution scales in parallel in ~10 steps instead of 1,024 sequential token steps.
- **Why it breaks:** Waiting or movement limit (moving data across memory, wires, or steps takes fixed time and energy). When sequence length N is smaller than head dimension d (very tiny.
- **Disproof test:** Objection: Doesn't ReLU linear attention lose sharp local focus compared to softmax? Check: EfficientViT pairs linear attention with lightweight depthwise convolutions to restore crisp local spatial mixing at minimal cost.
- **Verified proof:** [Lab Check] lab02_pruning_and_hardware_sparsity measured dense mb = 32.00; unstructured 50pct csr mb = 48.02. At 50% sparsity, unstructured CSR balloons pointer overhead (48.0 MB vs 32.0 MB dense, 0.91x).
- **Takeaway:** At 50% sparsity, unstructured CSR balloons pointer overhead (48.0 MB vs 32.0 MB dense, 0.91x).

<!-- Speaker Notes: Emphasize the takeaway: At 50% sparsity, unstructured CSR balloons pointer overhead (48.0 MB vs 32.0 MB dense, 0.91x). -->

---

## Slide 05 · You shrink visual generators to run in seconds and split giant training runs

*High-resolution images and videos create huge token grids that explode work.*

**Why-Question:** How do you shrink visual generators to run in seconds and split giant training runs across chips without stalling on wires?

- **What happens:** Compress visual inputs with DC-AE and replace dense quadratic attention with EfficientViT/SANA linear or Radial sparse attention plus W4A4 SVDQuant. Place high-frequency Tensor Parallelism inside fast intra-node NVLink domains.
- **Why it works:** Shrinking visual token grids cuts quadratic attention by orders of magnitude. Placing Tensor Parallelism on fast intra-node NVLink and feeding many microbatches into Pipeline Parallelism shrinks wire delay and idle bubbles (p-1)/(m+p-1).
- **Why it breaks:** Feedback or delay limit (delayed or noisy signals let small errors compound before correction). If a visual scene requires pixel-exact dense tiny text everywhere, heavy latent compression can blur edges.
- **Disproof test:** Objection: Why not put 8-way Tensor Parallelism across 8 separate Ethernet servers? Check: TP synchronizes activations twice per transformer layer, so slow inter-node Ethernet stalls every layer.
- **Verified proof:** [Lab Check] lab03_quantization_granularity_and_qat measured per tensor int4 mse = 0.25; per group 32 int4 mse = 0.13. Finer per-group (G=16) INT4 scaling isolates 50x outliers and cuts quantization MSE 3.5x compared to per-tensor INT4.
- **Takeaway:** Finer per-group (G=16) INT4 scaling isolates 50x outliers and cuts quantization MSE 3.5x compared to per-tensor INT4.

<!-- Speaker Notes: Emphasize the takeaway: Finer per-group (G=16) INT4 scaling isolates 50x outliers and cuts quantization MSE 3.5x compared to per-tensor INT4. -->

---

## Slide 06 · A tiny model that fits in storage still crash a microcontroller, and how

*A microcontroller has a roomy storage shelf for weights but a tiny working desk for live sketches.*

**Why-Question:** Why does a tiny model that fits in storage still crash a microcontroller, and how do you design one family for every chip?

- **What happens:** Train one weight-sharing OFA supernet with progressive shrinking and soft-target distillation/NetAug. Shape the TinyNAS search space to the exact Flash and SRAM boundaries of the target microcontroller.
- **Why it works:** Slicing early high-resolution feature maps into spatial patches cuts peak live SRAM by 4x to 8x. Training one shared OFA supernet amortizes search across many chips without retraining from scratch.
- **Why it breaks:** Boundary constraint (hard physical, safety, or precision walls reject invalid states). If the target chip has abundant DRAM/SRAM or processes tiny low-resolution inputs, full-frame layer-by-layer execution fits without patch slicing or supernet search.
- **Disproof test:** Objection: Why not just quantize weights further to fix the SRAM crash? Check: Static weights live in Flash, not SRAM—shrinking weights leaves early-layer peak activation tensors unchanged.
- **Verified proof:** [Lab Check] lab04_hardware_aware_nas_and_tinyml_sram measured mcu sram budget kb = 256.00; full frame peak activation kb = 1568.00. Full-frame early activations (1568.0 KB) overflow 256 KB SRAM, while 4x4 patch inference shrinks peak activation SRAM 12.2x to 128.0 KB.
- **Takeaway:** Full-frame early activations (1568.0 KB) overflow 256 KB SRAM, while 4x4 patch inference shrinks peak activation SRAM 12.2x to 128.0 KB.

<!-- Speaker Notes: Emphasize the takeaway: Full-frame early activations (1568.0 KB) overflow 256 KB SRAM, while 4x4 patch inference shrinks peak activation SRAM 12.2x to 128.0 KB. -->

---

## Slide 07 · A tiny model learn much more from a big teacher's soft guesses than

*A hard answer label only tells a small model what is right and hides which other choices are close.*

**Why-Question:** Why can a tiny model learn much more from a big teacher's soft guesses than from the exact right answers alone?

- **What happens:** Compute teacher logits softened by temperature T and minimize combined hard CE plus T^2-scaled KL divergence. Optionally align intermediate feature maps for dense tasks like detection and segmentation.
- **Why it works:** Soft teacher scores expose inter-class similarity ratios per sample that one-hot labels erase. NetAug supplies extra gradient capacity during training with zero test-time cost.
- **Why it breaks:** Sample support limit (rare real-world cases absent from training data break generalization). If the teacher is inaccurate or has a massive capacity gap with the student.
- **Disproof test:** Objection: Why not just use standard dropout and heavy data augmentation on tiny models? Check: Tiny models suffer from underfitting, not overfitting—heavy dropout/augmentation hurts accuracy, whereas NetAug adds training capacity.
- **Verified proof:** [Lab Check] lab05_llm_outlier_quantization_and_kv_paging measured naive int4 outlier mse = 0.09; smoothquant int4 mse = 0.00. SmoothQuant cuts outlier INT4 error 28.8x, while PagedAttention drops KV waste from 64.65% to 1.11% (2.8x batch capacity).
- **Takeaway:** SmoothQuant cuts outlier INT4 error 28.8x, while PagedAttention drops KV waste from 64.65% to 1.11% (2.8x batch capacity).

<!-- Speaker Notes: Emphasize the takeaway: SmoothQuant cuts outlier INT4 error 28.8x, while PagedAttention drops KV waste from 64.65% to 1.11% (2.8x batch capacity). -->

---

## Slide 08 · Language models break under plain 4-bit rounding and run out of memory long

*Large language models carry a few huge input spikes that ruin plain 4-bit rounding.*

**Why-Question:** Why do language models break under plain 4-bit rounding and run out of memory long before math cores fill up?

- **What happens:** Identify activation outlier channels on calibration data and apply SmoothQuant migration or AWQ salient-channel scaling. Quantize weights, activations, and KV cache (e.g., W4A16 or QServe W4A8KV4) to cut HBM bytes fetched per token.
- **Why it works:** Per-channel scale migration preserves exact dot products while shrinking activation dynamic range for 4-bit/8-bit buckets, and block-level KV paging eliminates >60% contiguous max-length fragmentation.
- **Why it breaks:** Waiting or movement limit (moving data across memory, wires, or steps takes fixed time and energy). If workloads have uniform short fixed lengths with zero shared prompts and no.
- **Disproof test:** Objection: Why not just clip the 1% largest activation channels? Check: Those outlier channels carry core semantic features—clipping destroys perplexity, whereas equivalent scale migration preserves the exact dot product.
- **Verified proof:** [Lab Check] lab06_llm_post_training_and_peft_adaptation measured model params billions = 32.00; full finetune memory gb = 512.00. Full fine-tuning a 32B LLM requires ~512.0 GB of state.
- **Takeaway:** Full fine-tuning a 32B LLM requires ~512.0 GB of state.

<!-- Speaker Notes: Emphasize the takeaway: Full fine-tuning a 32B LLM requires ~512.0 GB of state. -->

---

## Slide 09 · How can you specialize a giant language model on one GPU without storing

*Full fine-tuning must track huge optimizer tables for every single weight, quickly overflowing GPU memory.*

**Why-Question:** How can you specialize a giant language model on one GPU without storing updates for billions of weights?

- **What happens:** Load the pretrained base model frozen (in 4-bit NormalFloat for QLoRA) to minimize base HBM footprint. Inject low-rank trainable adapters A and B (rank r << d) alongside SFT, RLHF, reasoning RL, or VILA alignment.
- **Why it works:** Updating only low-rank adapters cuts gradient and Adam optimizer state memory by 10x. To 100x while preserving pretrained representations and merging back at zero inference latency.
- **Why it breaks:** Sample support limit (rare real-world cases absent from training data break generalization). When pretraining on trillions of tokens or learning an entirely new language/modality from scratch, low-rank adapters can underfit compared to full-rank weight updates.
- **Disproof test:** Objection: Doesn't adding adapter layers slow down inference? Check: Because W + A B is linear, A B folds into W offline so inference runs the exact same single matrix multiply.
- **Verified proof:** [Lab Check] lab07_long_context_attention_sinks_and_lserve measured context tokens = 131072; full dense kv gb = 16.00. At 128k context, separating 25% retrieval heads from 75% sink+window streaming heads.
- **Takeaway:** At 128k context, separating 25% retrieval heads from 75% sink+window streaming heads.

<!-- Speaker Notes: Emphasize the takeaway: At 128k context, separating 25% retrieval heads from 75% sink+window streaming heads. -->

---

## Slide 10 · How can a language model read book-length inputs without storing and rescanning every

*In long documents, most attention heads only watch the opening cover words and recent lines.*

**Why-Question:** How can a language model read book-length inputs without storing and rescanning every word in every head?

- **What happens:** Pin initial attention-sink tokens so softmax always has a stable dump for unused attention mass (StreamingLLM). Profile/train head gates to identify the small set of retrieval heads vs.
- **Why it works:** Retaining opening sink tokens stabilizes softmax probability normalization for infinite streams. Restricting non-retrieval heads to sink-plus-window slashes KV memory and attention traffic without hurting long-range retrieval.
- **Why it breaks:** Waiting or movement limit (moving data across memory, wires, or steps takes fixed time and energy). If a workload forces every attention head simultaneously to cross-reference arbitrary distant tokens, compressing any head into a local window will degrade recall.
- **Disproof test:** Objection: Why do opening tokens get huge attention scores even when they are just punctuation or BOS? Check: Softmax must sum to 1 across all keys, so heads dump unneeded weight onto the earliest visible tokens.
- **Verified proof:** [Lab Check] lab08_efficient_vits_diffusion_and_distributed_training measured vae 8x tokens 1024px = 16384; dcae 32x tokens 1024px = 1024. 32x DC-AE cuts quadratic attention pairs 256x on 1024px images.
- **Takeaway:** 32x DC-AE cuts quadratic attention pairs 256x on 1024px images.

<!-- Speaker Notes: Emphasize the takeaway: 32x DC-AE cuts quadratic attention pairs 256x on 1024px images. -->

---

## Slide 11 · Big training runs stall on network wires and laptops crawl

*Sending full training updates across a thin pipe forces fast chips to wait at every step.*

**Why-Question:** Why do big training runs stall on network wires and laptops crawl?

- **What happens:** Accumulate velocity (not raw gradients) in DGC or project gradients onto rank-r matrices in PowerSGD so All-Reduce stays dense and O(1) to decode. Overlap WAN latency with D-step Delayed Gradient Averaging using the staleness-corrected update w - lr * (g_t - g_{t-D} + avg_g_{t-D}).
- **Why it works:** DGC and PowerSGD cut gradient bytes transmitted per step by 10x to 600x without densifying All-Reduce buffers, DGA hides speed-of-light network latency. Using staleness correction, disaggregated lanes remove prefill head-of-line stalls from decode latency, and 4-bit weights cut DRAM bytes read per generated token.
- **Why it breaks:** Waiting or movement limit (moving data across memory, wires, or steps takes fixed time and energy). If a training run already sits on ultra-fast NVLink with compute-bound large microbatches, or if a serving engine.
- **Disproof test:** Objection: Why not just use 99.9% sparse DGC everywhere instead of PowerSGD? Across many workers, irregular sparse indices from different GPUs union into a dense tensor during Ring All-Reduce.
- **Verified proof:** [Lab Check] lab09_knowledge_distillation_and_netaug measured hard label entropy bits = 0.00; teacher t1 entropy bits = 0.50. Raising teacher temperature T=1 -> T=4 lifts dark-knowledge entropy from 0.504 to 1.798 bits (exposing 44.07% near-miss cousin signal vs 0% in hard labels).
- **Takeaway:** Raising teacher temperature T=1 -> T=4 lifts dark-knowledge entropy from 0.504 to 1.798 bits (exposing 44.07% near-miss cousin signal vs 0% in hard labels).

<!-- Speaker Notes: Emphasize the takeaway: Raising teacher temperature T=1 -> T=4 lifts dark-knowledge entropy from 0.504 to 1.798 bits (exposing 44.07% near-miss cousin signal vs 0% in hard labels). -->

---

## Slide 12 · Deleting half the weights in a neural network fail to make it run

*Deleting weights at random scatters zeros across every row.*

**Why-Question:** Why can deleting half the weights in a neural network fail to make it run any faster?

- **What happens:** Score per-layer sensitivity using automated search (AMC/NetAdapt) instead of uniform pruning ratios. Prune whole channels or enforce 2:4 N:M block sparsity so live weights pack tightly.
- **Why it works:** Enforcing two non-zero weights in every group of four packs values with tiny. 2-bit index masks and streams contiguous rows into Sparse Tensor Cores without pointer chasing.
- **Why it breaks:** Waiting or movement limit (moving data across memory, wires, or steps takes fixed time and energy). Above ~90% extreme sparsity or on custom sparse accelerators (like EIE) that decode compressed columns in silicon, unstructured skipping can recover real speedups.
- **Disproof test:** Objection: Doesn't 50% pruning cut multiplications in half? Check: Measure dense FP16 vs.
- **Verified proof:** [Lab Check] lab10_efficient_vits_and_visual_autoregression measured tokens 1024px p16 = 4096; softmax attention m macs = 2147.48. At 1024x1024 (N=4096, d=64), ReLU linear attention cuts attention MACs 64.01x (2147.48M -> 33.55M).
- **Takeaway:** At 1024x1024 (N=4096, d=64), ReLU linear attention cuts attention MACs 64.01x (2147.48M -> 33.55M).

<!-- Speaker Notes: Emphasize the takeaway: At 1024x1024 (N=4096, d=64), ReLU linear attention cuts attention MACs 64.01x (2147.48M -> 33.55M). -->

---

## Slide 13 · How can shrinking 32-bit decimals down to 4-bit whole numbers keep a model's

*Quantizing swaps fine decimals for a tiny ruler with only a few evenly spaced ticks.*

**Why-Question:** How can shrinking 32-bit decimals down to 4-bit whole numbers keep a model's answers intact?

- **What happens:** Map real numbers to integers via affine scaling r = S(q - Z) for integer-only MatMul and Conv. Choose per-channel or per-group granularity and calibrate clipping range with MSE or KL divergence.
- **Why it works:** Giving each channel or small group its own scale prevents one extreme outlier from inflating the rounding step across the entire tensor. QAT lets weights adapt around rounding noise.
- **Why it breaks:** Information limit (missing or compressed facts cannot be reconstructed after they are lost). When all numbers in a layer sit in a narrow uniform band without.
- **Disproof test:** Objection: Won't clipping outliers lose important extreme values? Check: MSE/KL calibration balances clipping error on rare tails against rounding error across 99% of values.
- **Verified proof:** [Lab Check] lab11_distributed_training_and_zero_fsdp measured dp unsharded 70b mem gb = 1120.00; zero1 64gpu mem gb = 293.10. Across 64 GPUs on a 70B model, ZeRO-3/FSDP shrinks per-GPU state 64x (1120.0 GB -> 17.5.
- **Takeaway:** Across 64 GPUs on a 70B model, ZeRO-3/FSDP shrinks per-GPU state 64x (1120.0 GB -> 17.5.

<!-- Speaker Notes: Emphasize the takeaway: Across 64 GPUs on a 70B model, ZeRO-3/FSDP shrinks per-GPU state 64x (1120.0 GB -> 17.5. -->

---

## Slide 14 · Fast AI chips spend most of their time waiting on memory wires instead

*Every number must be carried from slow storage to a fast local desk before the chip can work on it.*

**Why-Question:** Why do fast AI chips spend most of their time waiting on memory wires instead of doing math?

- **What happens:** Measure arithmetic intensity (ops per byte) against the chip's peak-compute-to-bandwidth ridge point. Tile attention and elementwise ops inside fast on-chip SRAM so intermediate results never spill to slow HBM.
- **Why it works:** Keeping active tiles on fast on-chip SRAM avoids repeated off-chip HBM round-trips, CUDA. Graphs eliminate CPU launch stalls, and TinyEngine strips runtime interpreter metadata and duplicate buffers.
- **Why it breaks:** Waiting or movement limit (moving data across memory, wires, or steps takes fixed time and energy). Once batch size or reuse pushes arithmetic intensity above the chip's ridge point, memory waiting disappears and raw math throughput becomes the true ceiling.
- **Disproof test:** Objection: Why not just shrink parameter count to make inference faster? Compare a low-reuse depthwise layer against a high-reuse dense layer on a.
- **Verified proof:** [Lab Check] lab12_production_serving_and_distributed_training_ii measured powersgd rank4 4096sq compression x = 512.00; one bit grad compression x = 31.80. PowerSGD (rank-4 on 4096x4096) cuts gradient traffic 512.0x and 1-Bit cuts it 31.8x.
- **Takeaway:** PowerSGD (rank-4 on 4096x4096) cuts gradient traffic 512.0x and 1-Bit cuts it 31.8x.

<!-- Speaker Notes: Emphasize the takeaway: PowerSGD (rank-4 on 4096x4096) cuts gradient traffic 512.0x and 1-Bit cuts it 31.8x. -->

---

## Slide 15 · Hardware-Aware Compression Will Unlock Private On-Device AI Through 2031

*[3-5 Year Outlook] Between 2027 and 2031, low-bit quantization and structured pruning will move heavy inference from cloud racks onto local edge chips.*

**Why-Question:** Why does cutting weight precision from sixteen bits to four bits often speed up real chips more than removing random weights?

- **What happens:** Random weight removal leaves scattered gaps that still force memory controllers to fetch full data blocks.
- **Why it works:** Low-bit quantization shrinks every stored number uniformly, cutting memory traffic directly by up to four times on real hardware.
- **Why it breaks:** Boundary constraint: extreme compression clips rare outlier activations, causing sudden accuracy drops on hard reasoning tasks.
- **Disproof test:** Measure end-to-end latency, watt-hours, and accuracy on outlier-heavy tasks before and after four-bit quantization.
- **Verified proof:** [3-5 Year Outlook] Grounded in 12 audited first-principles modules and 12 deterministic local lab checks.
- **Takeaway:** Compress in shapes the memory bus actually skips, and always guard rare outlier channels.

<!-- Speaker Notes: Emphasize the takeaway: Compress in shapes the memory bus actually skips, and always guard rare outlier channels. -->
