# MIT 6.5940 Efficient AI Computing — Keynote Slide Deck

> **Review Gate:** `review_status: "draft_awaiting_meaning_review"` | `claims_allowed: false` | **Anchor:** MIT 6.5940 TinyML and Efficient Deep Learning Computing (Song Han)

---

## Slide 01 · MIT 6.5940 Efficient AI Computing

*Cutting Math Operations Rarely Speeds Up Chips Until You Shrink Memory Traffic in Hardware-Aligned Shapes*

---

## Slide 02 · Five Plain Steps Explain How Efficient AI Runs Fast on Real Silicon

*Moving data across memory wires costs far more time and energy than doing arithmetic; efficient AI shrinks bytes moved in shapes real chips accelerate.*

**Why-Question:** Why does cutting half the math operations in a neural network often fail to speed up real hardware at all?

- **What happens:** Engineers measure memory traffic, on-chip SRAM ceilings, and outlier ranges directly before choosing pruning, quantization, or serving layouts.
- **Why it works:** Attacking the true physical bottleneck — bytes moved per answer — turns theoretical compression into real wall-clock speedups and lower watt bills.
- **Why it breaks:** Waiting or movement limit: any compression scheme that adds irregular index pointers or breaks memory alignment can run slower than dense code.
- **Disproof test:** Ask a newcomer to read these five steps and predict why random weight removal often runs slower than dense matrix math on a GPU.
- **Evidence:** MIT 6.5940 hardware-roofline measurements and TinyML deployments prove memory hierarchy governs both edge microcontrollers and cloud GPU clusters.
- **Takeaway:** Count bytes moved across memory wires first; real speed comes from hardware-aligned compression, never raw math counts alone.

<!-- Speaker Notes: Once the audience sees how idle GPU math units sit during single-user decode, every technique in efficient AI clicks into place. -->

---

## Slide 03 · IO-Aware Tiling Cuts Off-Chip Memory Traffic Without Changing a Single Math Result

*Keeping intermediate attention scores inside tiny fast on-chip SRAM eliminates repeated round trips to slow main memory, speeding up GPUs dramatically with exact math.*

**Why-Question:** Why does rewriting attention to stay inside tiny fast on-chip SRAM speed up GPUs dramatically without removing a single math operation?

- **What happens:** Tiled attention keeps intermediate score matrices inside on-chip SRAM rather than writing and re-reading them from slow high-bandwidth memory.
- **Why it works:** Eliminating repeated off-chip memory round trips cuts total bytes moved dramatically while preserving exact numerical output.
- **Why it breaks:** Waiting or movement limit: if tile sizes exceed on-chip SRAM capacity, spills back to slow memory erase the speedup immediately.
- **Disproof test:** Measure total off-chip memory bytes transferred and wall-clock latency on long sequences for standard attention versus SRAM-tiled FlashAttention.
- **Evidence:** FlashAttention (Dao et al.) proved IO-aware SRAM tiling delivers major real-world GPU speedups and linear memory scaling without approximating attention math.
- **Takeaway:** Keep intermediate tensors inside fast on-chip SRAM; avoiding memory round trips beats shaving arithmetic operations.

<!-- Speaker Notes: Same exact math, radically less off-chip memory traffic — that is the core principle of IO-aware algorithm design. -->

---

## Slide 04 · Structured 2:4 Sparsity Accelerates GPUs While Unstructured Pruning Slows Them Down

*Deleting scattered random weights requires bulky index pointers that break parallel memory reads; enforcing regular 2:4 zero blocks lets sparse Tensor Cores skip zeros at full speed.*

**Why-Question:** Why does deleting half the weights at random make a neural network bigger in memory and slower to run on a modern GPU?

- **What happens:** Structured 2:4 pruning removes exactly two weights out of every four, matching hardware sparse tensor instructions with minimal metadata.
- **Why it works:** Regular zero patterns eliminate bulky index pointers and keep memory fetches aligned for parallel execution.
- **Why it breaks:** Waiting or movement limit: irregular sparsity breaks contiguous memory bursts and forces pointer chasing that runs slower than dense math.
- **Disproof test:** Measure real memory footprint and execution speed at fifty percent sparsity for dense weights, unstructured CSR format, and structured 2:4 format.
- **Evidence:** NVIDIA Ampere and Hopper sparse Tensor Core benchmarks confirm structured 2:4 sparsity delivers real speedups where unstructured pruning stalls.
- **Takeaway:** Prune only in regular patterns your target chip can skip natively; unstructured zeros waste memory on index metadata.

<!-- Speaker Notes: Hardware alignment decides whether sparsity speeds you up or slows you down. -->

---

## Slide 05 · Fine-Grained Group Quantization Isolates Rare Outliers in 4-Bit Weights

*One giant weight inside a layer stretches sixteen 4-bit buckets too wide for normal neighbors; assigning separate scales to small weight groups restores sharp precision.*

**Why-Question:** Why does one single large weight inside a layer ruin 4-bit accuracy for thousands of normal weights around it?

- **What happens:** Weights are divided into small contiguous groups, each scaled independently into 4-bit integers rather than sharing one coarse tensor scale.
- **Why it works:** Local scale factors quarantine extreme values inside tiny blocks so normal weights retain full 4-bit resolution.
- **Why it breaks:** Information limit: forcing wide dynamic ranges into sixteen discrete buckets destroys fine numerical differences unless ranges are split locally.
- **Disproof test:** Measure 4-bit quantization error and model perplexity on outlier-heavy weights under per-tensor versus small-group scaling.
- **Evidence:** AWQ, GPTQ, and modern INT4 group-quantization methods established small-group scaling as the standard recipe for lossless 4-bit LLM weights.
- **Takeaway:** Use small per-group scales for 4-bit quantization so rare large weights never crush the precision of normal weights.

<!-- Speaker Notes: Sixteen buckets cannot span tiny and giant numbers at once — small group scales quarantine outliers cleanly. -->

---

## Slide 06 · Patch-Based Execution Fits Vision Models Inside Tiny Microcontroller SRAM

*Early high-resolution image layers overflow tiny edge SRAM even when model weights fit in flash; executing small spatial patches one at a time cuts peak working memory dramatically.*

**Why-Question:** Why do early layers of an image network crash tiny edge chips even when the total model weights easily fit in flash memory?

- **What happens:** Early memory-heavy vision layers execute one small spatial patch at a time so peak activation buffers stay inside tiny microcontroller SRAM.
- **Why it works:** Peak working memory depends on patch area rather than full image area, shrinking SRAM demand sharply with identical outputs.
- **Why it breaks:** Boundary constraint: exceeding physical on-chip SRAM triggers hard out-of-memory failure because microcontrollers have no fallback disk swap.
- **Disproof test:** Measure peak activation SRAM for full-frame inference versus patch-based execution on a constrained microcontroller budget.
- **Evidence:** MCUNet and Once-for-All (MIT Han Lab) demonstrated live ImageNet-class vision running inside 256 KB microcontroller SRAM via patch-based scheduling.
- **Takeaway:** Schedule early layers patch-by-patch to respect hard SRAM ceilings on edge devices, and use weight-sharing super-networks to specialize across chips.

<!-- Speaker Notes: Same exact network, zero accuracy loss — changing execution order from full-frame to small patches unlocks two-dollar edge chips. -->

---

## Slide 07 · SmoothQuant Tames Activation Outliers While PagedAttention Stops KV Memory Waste

*Mathematically shifting outlier scale from activations into weights protects 4-bit accuracy, while paging KV caches on demand reclaims wasted contiguous memory for higher batch sizes.*

**Why-Question:** Why do language models break under naive low-bit activation quantization, and why do contiguous KV caches waste over half of GPU memory?

- **What happens:** SmoothQuant shifts scaling difficulty from spiky activations onto smooth weights, while PagedAttention allocates non-contiguous memory pages on demand.
- **Why it works:** Balanced ranges preserve low-bit accuracy, and on-demand paging reclaims empty pre-allocated cache slots for additional concurrent users.
- **Why it breaks:** Waiting or movement limit: pre-allocating contiguous maximum-length slots starves batch concurrency and wastes expensive GPU memory.
- **Disproof test:** Measure low-bit activation error before and after SmoothQuant, and measure wasted KV memory under contiguous versus paged allocation.
- **Evidence:** SmoothQuant (MIT Han Lab) and PagedAttention / vLLM (UC Berkeley) transformed production LLM quantization and high-throughput serving.
- **Takeaway:** Balance activation outliers mathematically before quantizing, and page KV memory dynamically so concurrent users share every gigabyte.

<!-- Speaker Notes: SmoothQuant fixes activation precision mathematically; PagedAttention fixes GPU memory fragmentation structurally. -->

---

## Slide 08 · Low-Rank Adapters and 4-Bit Base Weights Shrink Fine-Tuning Memory to One GPU

*Full fine-tuning stores massive optimizer states for every parameter; freezing 4-bit base weights and training tiny low-rank adapters fits frontier adaptation onto a single workstation card.*

**Why-Question:** Why does fine-tuning a large language model normally require a multi-GPU server, and how can QLoRA run it on a single card?

- **What happens:** Base model weights stay frozen in 4-bit precision while compact low-rank adapter pairs absorb task-specific gradient updates.
- **Why it works:** Freezing base weights eliminates optimizer states for almost all parameters, cutting training memory from multi-node clusters to one GPU.
- **Why it breaks:** Sample support limit: low-rank adapters struggle when a new domain demands broad factual knowledge far outside the frozen base model.
- **Disproof test:** Compare exact training memory footprint and downstream task accuracy across full fine-tuning, FP16 LoRA, and 4-bit QLoRA.
- **Evidence:** LoRA and QLoRA (Dettmers et al.) proved 4-bit frozen base weights plus low-rank adapters match full fine-tuning quality on standard tasks using a single GPU.
- **Takeaway:** Freeze quantized base weights and train tiny low-rank adapters whenever task adaptation stays close to pre-trained capabilities.

<!-- Speaker Notes: Eliminating optimizer states on frozen quantized weights is what democratized custom LLM fine-tuning. -->

---

## Slide 09 · Pinning Attention Sinks and Separating Head Roles Slashes Long-Context Cache Reads

*Evicting the first few tokens breaks softmax stability; pinning those opening sinks and keeping full history only on retrieval heads cuts long-context KV traffic dramatically.*

**Why-Question:** Why does dropping the very first few tokens of a long conversation break transformer accuracy even when those opening words seem unimportant?

- **What happens:** Attention heads are split into full-context retrieval heads and lightweight streaming heads that retain only opening sink tokens plus a local window.
- **Why it works:** Pinning opening sink tokens keeps softmax stable while shrinking memory reads on the majority of heads that never look far back.
- **Why it breaks:** Waiting or movement limit: keeping dense full-history caches on local streaming heads wastes most of long-context memory bandwidth.
- **Disproof test:** Measure KV-cache footprint and long-context retrieval accuracy for dense full caches versus sink-pinned retrieval-only DuoAttention.
- **Evidence:** StreamingLLM and DuoAttention (MIT Han Lab) proved pinning opening sinks stabilizes infinite streaming while splitting head roles cuts long-context KV memory sharply.
- **Takeaway:** Pin opening sink tokens and allocate full long-context memory strictly to retrieval heads.

<!-- Speaker Notes: Most attention heads only care about nearby words plus opening sinks — stop paying full long-context memory bills for local heads. -->

---

## Slide 10 · Deep Compression Autoencoders and Linear Attention Break Quadratic Vision Scaling

*Standard image self-attention slows down quadratically with resolution; stronger spatial compression, linear attention kernels, and coarse-to-fine scale prediction break that ceiling.*

**Why-Question:** Why do high-resolution image transformers slow down quadratically as image width doubles, and how do modern vision architectures break that wall?

- **What happens:** Stronger spatial compression, linear-time attention kernels, and coarse-to-fine scale prediction replace dense quadratic pixel-by-pixel vision models.
- **Why it works:** Cutting token count before attention shrinks quadratic cost by the square of compression, while linear kernels remove quadratic scaling altogether.
- **Why it breaks:** Waiting or movement limit: over-compressing spatial patches without strong residual decoders blurs fine text and thin edges.
- **Disproof test:** Measure attention operations and wall-clock latency on high-resolution images across standard softmax, DC-AE, ReLU linear attention, and next-scale VAR.
- **Evidence:** DC-AE, EfficientViT, SANA, and VAR established high-compression latents, linear attention, and coarse-to-fine prediction as the foundation of fast high-resolution vision.
- **Takeaway:** Shrink visual token count early, use linear attention for high-resolution maps, and generate coarse-to-fine scales rather than raster pixels.

<!-- Speaker Notes: High-resolution vision efficiency comes from attacking quadratic scaling directly rather than waiting for faster GPUs. -->

---

## Slide 11 · Soft Teacher Probabilities Transfer Hidden Class Structure With Zero Serving Cost

*Hard ground-truth labels discard how similar classes relate; temperature-softened teacher probabilities and train-only width augmentation transfer rich structure at zero test-time overhead.*

**Why-Question:** Why does a small student model learn far better from a large teacher's softened probability scores than from exact one-hot ground-truth labels?

- **What happens:** Students train against temperature-softened teacher probabilities and temporary auxiliary training width that disappears completely at test time.
- **Why it works:** Soft probabilities reveal inter-class similarity structure that hard labels discard, guiding compact students to sharper decision boundaries.
- **Why it breaks:** Sample support limit: if the teacher is miscalibrated or biased on rare classes, distillation faithfully copies those teacher errors into the student.
- **Disproof test:** Compare compact student accuracy trained on hard labels versus softened teacher probabilities and train-only width augmentation at identical serving cost.
- **Evidence:** Hinton's knowledge distillation and MIT Han Lab's NetAug prove soft relational targets and train-only capacity lift tiny-model accuracy with zero serving overhead.
- **Takeaway:** Extract rich relational signal from soft teacher probabilities and train-only width augmentation so small deployment models stay fast and accurate.

<!-- Speaker Notes: Hard labels throw away relational structure; soft teacher probabilities transfer it into tiny deployment models at zero inference cost. -->

---

## Slide 12 · Sharded ZeRO-3 State and Deep Microbatch Pipelines Scale Training Across Large Clusters

*Replicating full optimizer states on every GPU hits memory walls immediately; sharding state via ZeRO/FSDP, using ring collectives, and deep microbatching keep clusters busy.*

**Why-Question:** Why does replicating a large model across dozens of GPUs fail immediately, and how do sharding and microbatching keep clusters busy?

- **What happens:** ZeRO-3 shards all training state across GPUs, Ring All-Reduce decentralizes gradient sums, and fine microbatching keeps pipeline stages filled.
- **Why it works:** Sharding eliminates redundant copies, ring collectives balance link bandwidth, and fine microbatches hide pipeline fill-and-drain delays.
- **Why it breaks:** Feedback or delay limit: slow interconnects or tiny batch sizes let communication latency dominate GPU compute time.
- **Disproof test:** Measure per-GPU memory across ZeRO stages, ring versus central server bandwidth, and pipeline idle fraction across microbatch counts.
- **Evidence:** DeepSpeed ZeRO, PyTorch FSDP, and Megatron-LM 3D parallelism established sharded state and deep microbatching as the backbone of large-scale training.
- **Takeaway:** Shard every redundant training state, use peer-to-peer ring collectives, and size microbatches deep enough to keep pipeline stages full.

<!-- Speaker Notes: Distributed training efficiency is pure systems accounting: eliminate redundant copies, balance network links, and shrink pipeline bubbles. -->

---

## Slide 13 · Disaggregated Serving, Gradient Compression, and 4-Bit Laptop Weights Close the Edge-to-Cloud Loop

*Separating bursty prompt prefill from steady token decode removes cloud jitter, while 4-bit quantization unlocks fast private inference directly on local laptops.*

**Why-Question:** Why does mixing long prompt prefill and single-token decode on the same GPU cause choppy reply delays, and how does 4-bit compression unlock fast local laptops?

- **What happens:** Cloud clusters separate prefill from decode pools and compress cross-site gradients, while local laptops run 4-bit quantized weights at full memory-bus speed.
- **Why it works:** Separating bursty compute from steady memory-bound decoding removes interference, and 4-bit weights cut laptop memory traffic nearly fourfold.
- **Why it breaks:** Waiting or movement limit: colocating heavy prefills with interactive decodes forces every streaming user to wait behind long prompts.
- **Disproof test:** Measure token-to-token jitter under colocated versus disaggregated serving, and compare live local laptop decode speed at FP16 versus INT4.
- **Evidence:** DistServe disaggregated serving, PowerSGD gradient compression, and 4-bit local engines (llama.cpp / MLX) prove bandwidth alignment governs both cloud and edge.
- **Takeaway:** Disaggregate bursty prefill from steady decode in the cloud, and use 4-bit quantization to unlock real-time AI directly on local laptops.

<!-- Speaker Notes: Four-bit compression turns ordinary consumer unified memory into a fast private AI engine. -->

---

## Slide 14 · Hardware-Aware Compression Will Shift Everyday AI Onto Private Local Devices Through 2031

*[3-5 Year Outlook] Between 2027 and 2031, outlier-safe 4-bit weights, paged sparse caches, and IO-aware kernels will move routine inference from cloud racks onto private local chips.*

**Why-Question:** Why will hardware-aligned compression deliver bigger cost and privacy gains than cloud GPU scaling alone over the next five years?

- **What happens:** Hardware-aligned compression stacks shift routine language and vision inference onto private local devices while reserving cloud clusters for frontier bursts.
- **Why it works:** Shrinking weight and cache bytes brings strong models cleanly inside consumer unified-memory and microcontroller SRAM budgets.
- **Why it breaks:** Boundary constraint: pushing compression past outlier-safe thresholds silently degrades rare reasoning edge cases unless calibrated on real tasks.
- **Disproof test:** Compare total cost, privacy exposure, and task accuracy for local 4-bit quantized inference versus cloud APIs across everyday workloads.
- **Evidence:** [3-5 Year Outlook] Grounded in MIT 6.5940 hardware-roofline scaling, TinyML SRAM engineering, and consumer unified-memory bandwidth trajectories.
- **Takeaway:** Design models and kernels directly for the memory hierarchy; efficiency is what turns frontier research into private, ubiquitous computing.

<!-- Speaker Notes: Efficiency is no longer just about saving cloud dollars — it is what brings private AI onto every local device. -->
