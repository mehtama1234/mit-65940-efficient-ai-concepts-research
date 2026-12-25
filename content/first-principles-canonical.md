# MIT 6.5940 Efficient AI Computing

> **Review Gate:** `review_status: "draft_awaiting_meaning_review"` | `claims_allowed: false` | **Anchor:** MIT 6.5940 TinyML and Efficient Deep Learning Computing (Song Han)

## 01 · Five Plain Steps Explain How Efficient AI Runs Fast on Real Silicon
> Moving data across memory wires costs far more time and energy than doing arithmetic; efficient AI shrinks bytes moved in shapes real chips accelerate.

- **Why-Question:** Why does cutting half the math operations in a neural network often fail to speed up real hardware at all?

### Explanation
Modern AI chips execute trillions of multiplications per second, yet their off-chip memory buses move bytes far more slowly. During single-user decoding, a chip's math units sit almost completely idle while waiting for weights to travel across memory wires. Optimizing theoretical operation counts without fixing memory traffic misses the real wall.

This guide builds efficient AI in five plain steps. Step 1 plots arithmetic intensity against the hardware roofline to see whether memory or compute limits speed. Step 2 prunes weights only in structured patterns hardware skips natively. Step 3 shrinks number precision while guarding rare outlier channels. Step 4 compresses attention caches and visual tokens so long inputs fit on real silicon. Step 5 shards distributed training and separates prefill from decode cleanly.

- **What happens:** Engineers measure memory traffic, on-chip SRAM ceilings, and outlier ranges directly before choosing pruning, quantization, or serving layouts.
- **Why it works:** Attacking the true physical bottleneck — bytes moved per answer — turns theoretical compression into real wall-clock speedups and lower watt bills.
- **Why it breaks:** Waiting or movement limit: any compression scheme that adds irregular index pointers or breaks memory alignment can run slower than dense code.
- **How to prove it wrong:** Ask a newcomer to read these five steps and predict why random weight removal often runs slower than dense matrix math on a GPU.
- **Verified proof:** MIT 6.5940 hardware-roofline measurements and TinyML deployments prove memory hierarchy governs both edge microcontrollers and cloud GPU clusters.
- **Takeaway:** Count bytes moved across memory wires first; real speed comes from hardware-aligned compression, never raw math counts alone.
- **Speaker note:** Once the audience sees how idle GPU math units sit during single-user decode, every technique in efficient AI clicks into place.

## 02 · IO-Aware Tiling Cuts Off-Chip Memory Traffic Without Changing a Single Math Result
> Keeping intermediate attention scores inside tiny fast on-chip SRAM eliminates repeated round trips to slow main memory, speeding up GPUs dramatically with exact math.

- **Why-Question:** Why does rewriting attention to stay inside tiny fast on-chip SRAM speed up GPUs dramatically without removing a single math operation?

### Explanation
Single-token decoding and standard long-sequence attention perform very little math per byte read from off-chip high-bandwidth memory (HBM), starving the chip's math units. Standard attention worsens this bottleneck by writing giant intermediate score matrices out to slow off-chip memory and reading them right back for softmax normalization.

FlashAttention changes memory access order while keeping the mathematical output exact. It breaks queries, keys, and values into small blocks that fit inside fast on-chip SRAM. It computes exact softmax updates on the fly and writes only the final output back to main memory.

- **What happens:** Tiled attention keeps intermediate score matrices inside on-chip SRAM rather than writing and re-reading them from slow high-bandwidth memory.
- **Why it works:** Eliminating repeated off-chip memory round trips cuts total bytes moved dramatically while preserving exact numerical output.
- **Why it breaks:** Waiting or movement limit: if tile sizes exceed on-chip SRAM capacity, spills back to slow memory erase the speedup immediately.
- **How to prove it wrong:** Measure total off-chip memory bytes transferred and wall-clock latency on long sequences for standard attention versus SRAM-tiled FlashAttention.
- **Verified proof:** FlashAttention (Dao et al.) proved IO-aware SRAM tiling delivers major real-world GPU speedups and linear memory scaling without approximating attention math.
- **Takeaway:** Keep intermediate tensors inside fast on-chip SRAM; avoiding memory round trips beats shaving arithmetic operations.
- **Speaker note:** Same exact math, radically less off-chip memory traffic — that is the core principle of IO-aware algorithm design.

## 03 · Structured 2:4 Sparsity Accelerates GPUs While Unstructured Pruning Slows Them Down
> Deleting scattered random weights requires bulky index pointers that break parallel memory reads; enforcing regular 2:4 zero blocks lets sparse Tensor Cores skip zeros at full speed.

- **Why-Question:** Why does deleting half the weights at random make a neural network bigger in memory and slower to run on a modern GPU?

### Explanation
When you zero out weights scattered randomly across a matrix, the chip still needs extra coordinate indices telling it where every surviving weight lives. Those index pointers often consume more bytes than the deleted weights saved, and irregular scattered reads break parallel GPU memory bursts.

Structured 2:4 sparsity enforces a hardware-friendly rule: inside every contiguous group of four weights, keep exactly two. That regular pattern needs only tiny two-bit metadata per surviving weight, shrinks memory footprint cleanly, and lets dedicated sparse Tensor Cores skip the zeros natively.

- **What happens:** Structured 2:4 pruning removes exactly two weights out of every four, matching hardware sparse tensor instructions with minimal metadata.
- **Why it works:** Regular zero patterns eliminate bulky index pointers and keep memory fetches aligned for parallel execution.
- **Why it breaks:** Waiting or movement limit: irregular sparsity breaks contiguous memory bursts and forces pointer chasing that runs slower than dense math.
- **How to prove it wrong:** Measure real memory footprint and execution speed at fifty percent sparsity for dense weights, unstructured CSR format, and structured 2:4 format.
- **Verified proof:** NVIDIA Ampere and Hopper sparse Tensor Core benchmarks confirm structured 2:4 sparsity delivers real speedups where unstructured pruning stalls.
- **Takeaway:** Prune only in regular patterns your target chip can skip natively; unstructured zeros waste memory on index metadata.
- **Speaker note:** Hardware alignment decides whether sparsity speeds you up or slows you down.

## 04 · Fine-Grained Group Quantization Isolates Rare Outliers in 4-Bit Weights
> One giant weight inside a layer stretches sixteen 4-bit buckets too wide for normal neighbors; assigning separate scales to small weight groups restores sharp precision.

- **Why-Question:** Why does one single large weight inside a layer ruin 4-bit accuracy for thousands of normal weights around it?

### Explanation
Four-bit integers provide only sixteen discrete numerical levels. When one scale factor covers an entire weight tensor, a single rare outlier stretches sixteen steps across a huge range. Thousands of normal weights then collapse onto the same rounded bucket.

Group-wise quantization assigns an independent scale factor to every small contiguous block of weights. A rare outlier inside one tiny group stretches only that small block, leaving every surrounding group tightly packed around its true values at negligible metadata cost.

- **What happens:** Weights are divided into small contiguous groups, each scaled independently into 4-bit integers rather than sharing one coarse tensor scale.
- **Why it works:** Local scale factors quarantine extreme values inside tiny blocks so normal weights retain full 4-bit resolution.
- **Why it breaks:** Information limit: forcing wide dynamic ranges into sixteen discrete buckets destroys fine numerical differences unless ranges are split locally.
- **How to prove it wrong:** Measure 4-bit quantization error and model perplexity on outlier-heavy weights under per-tensor versus small-group scaling.
- **Verified proof:** AWQ, GPTQ, and modern INT4 group-quantization methods established small-group scaling as the standard recipe for lossless 4-bit LLM weights.
- **Takeaway:** Use small per-group scales for 4-bit quantization so rare large weights never crush the precision of normal weights.
- **Speaker note:** Sixteen buckets cannot span tiny and giant numbers at once — small group scales quarantine outliers cleanly.

## 05 · Patch-Based Execution Fits Vision Models Inside Tiny Microcontroller SRAM
> Early high-resolution image layers overflow tiny edge SRAM even when model weights fit in flash; executing small spatial patches one at a time cuts peak working memory dramatically.

- **Why-Question:** Why do early layers of an image network crash tiny edge chips even when the total model weights easily fit in flash memory?

### Explanation
Tiny microcontrollers inside cameras, wearables, and industrial sensors hold only a few hundred kilobytes of working SRAM. Even a compact vision model generates massive high-resolution feature maps in its first three layers, overflowing working memory immediately when computed one full image frame at a time.

Patch-based execution runs one small spatial tile through the first several memory-heavy layers at a time, stitching only the compact low-resolution outputs before executing the rest of the network. Paired with Once-for-All (OFA) weight-sharing super-networks, one trained model specializes across dozens of diverse edge chips without retraining from scratch.

- **What happens:** Early memory-heavy vision layers execute one small spatial patch at a time so peak activation buffers stay inside tiny microcontroller SRAM.
- **Why it works:** Peak working memory depends on patch area rather than full image area, shrinking SRAM demand sharply with identical outputs.
- **Why it breaks:** Boundary constraint: exceeding physical on-chip SRAM triggers hard out-of-memory failure because microcontrollers have no fallback disk swap.
- **How to prove it wrong:** Measure peak activation SRAM for full-frame inference versus patch-based execution on a constrained microcontroller budget.
- **Verified proof:** MCUNet and Once-for-All (MIT Han Lab) demonstrated live ImageNet-class vision running inside 256 KB microcontroller SRAM via patch-based scheduling.
- **Takeaway:** Schedule early layers patch-by-patch to respect hard SRAM ceilings on edge devices, and use weight-sharing super-networks to specialize across chips.
- **Speaker note:** Same exact network, zero accuracy loss — changing execution order from full-frame to small patches unlocks two-dollar edge chips.

## 06 · SmoothQuant Tames Activation Outliers While PagedAttention Stops KV Memory Waste
> Mathematically shifting outlier scale from activations into weights protects 4-bit accuracy, while paging KV caches on demand reclaims wasted contiguous memory for higher batch sizes.

- **Why-Question:** Why do language models break under naive low-bit activation quantization, and why do contiguous KV caches waste over half of GPU memory?

### Explanation
Large language models concentrate sharp numerical spikes inside specific activation channels across every token. Quantizing activations directly clips those spikes and wrecks accuracy. SmoothQuant divides those hard activation channels down while multiplying matching weight columns up by the exact same factor — leaving the math identical while making both sides easy to quantize.

At serving time, reserving one giant contiguous memory block for every user's maximum possible reply leaves most allocated GPU memory sitting empty. PagedAttention splits the KV cache into small non-contiguous pages allocated strictly as tokens arrive, eliminating fragmentation and multiplying concurrent batch capacity.

- **What happens:** SmoothQuant shifts scaling difficulty from spiky activations onto smooth weights, while PagedAttention allocates non-contiguous memory pages on demand.
- **Why it works:** Balanced ranges preserve low-bit accuracy, and on-demand paging reclaims empty pre-allocated cache slots for additional concurrent users.
- **Why it breaks:** Waiting or movement limit: pre-allocating contiguous maximum-length slots starves batch concurrency and wastes expensive GPU memory.
- **How to prove it wrong:** Measure low-bit activation error before and after SmoothQuant, and measure wasted KV memory under contiguous versus paged allocation.
- **Verified proof:** SmoothQuant (MIT Han Lab) and PagedAttention / vLLM (UC Berkeley) transformed production LLM quantization and high-throughput serving.
- **Takeaway:** Balance activation outliers mathematically before quantizing, and page KV memory dynamically so concurrent users share every gigabyte.
- **Speaker note:** SmoothQuant fixes activation precision mathematically; PagedAttention fixes GPU memory fragmentation structurally.

## 07 · Low-Rank Adapters and 4-Bit Base Weights Shrink Fine-Tuning Memory to One GPU
> Full fine-tuning stores massive optimizer states for every parameter; freezing 4-bit base weights and training tiny low-rank adapters fits frontier adaptation onto a single workstation card.

- **Why-Question:** Why does fine-tuning a large language model normally require a multi-GPU server, and how can QLoRA run it on a single card?

### Explanation
Full fine-tuning stores far more than model weights alone. For every parameter, standard optimizers maintain full-precision master copies, gradients, and two momentum buffers — multiplying memory footprint many times over and forcing multi-GPU clusters.

Low-Rank Adaptation (LoRA) freezes the base weights and trains tiny low-rank adapter matrices beside them, eliminating optimizer memory for ninety-nine percent of parameters. QLoRA compresses the frozen base weights into 4-bit storage as well, bringing large-model adaptation comfortably inside a single workstation GPU.

- **What happens:** Base model weights stay frozen in 4-bit precision while compact low-rank adapter pairs absorb task-specific gradient updates.
- **Why it works:** Freezing base weights eliminates optimizer states for almost all parameters, cutting training memory from multi-node clusters to one GPU.
- **Why it breaks:** Sample support limit: low-rank adapters struggle when a new domain demands broad factual knowledge far outside the frozen base model.
- **How to prove it wrong:** Compare exact training memory footprint and downstream task accuracy across full fine-tuning, FP16 LoRA, and 4-bit QLoRA.
- **Verified proof:** LoRA and QLoRA (Dettmers et al.) proved 4-bit frozen base weights plus low-rank adapters match full fine-tuning quality on standard tasks using a single GPU.
- **Takeaway:** Freeze quantized base weights and train tiny low-rank adapters whenever task adaptation stays close to pre-trained capabilities.
- **Speaker note:** Eliminating optimizer states on frozen quantized weights is what democratized custom LLM fine-tuning.

## 08 · Pinning Attention Sinks and Separating Head Roles Slashes Long-Context Cache Reads
> Evicting the first few tokens breaks softmax stability; pinning those opening sinks and keeping full history only on retrieval heads cuts long-context KV traffic dramatically.

- **Why-Question:** Why does dropping the very first few tokens of a long conversation break transformer accuracy even when those opening words seem unimportant?

### Explanation
Because softmax attention weights must always sum to one, transformers park leftover probability mass on the opening tokens of a sequence — called attention sinks. If a sliding window evicts those opening tokens once a conversation grows long, leftover probability mass spills unpredictably across recent words and output collapses.

DuoAttention reveals a second structural saving: only a small fraction of attention heads actually retrieve distant facts across a long document, while most heads track only local grammar and attention sinks. Keeping full history strictly on retrieval heads cuts long-context KV memory and decode bandwidth dramatically.

- **What happens:** Attention heads are split into full-context retrieval heads and lightweight streaming heads that retain only opening sink tokens plus a local window.
- **Why it works:** Pinning opening sink tokens keeps softmax stable while shrinking memory reads on the majority of heads that never look far back.
- **Why it breaks:** Waiting or movement limit: keeping dense full-history caches on local streaming heads wastes most of long-context memory bandwidth.
- **How to prove it wrong:** Measure KV-cache footprint and long-context retrieval accuracy for dense full caches versus sink-pinned retrieval-only DuoAttention.
- **Verified proof:** StreamingLLM and DuoAttention (MIT Han Lab) proved pinning opening sinks stabilizes infinite streaming while splitting head roles cuts long-context KV memory sharply.
- **Takeaway:** Pin opening sink tokens and allocate full long-context memory strictly to retrieval heads.
- **Speaker note:** Most attention heads only care about nearby words plus opening sinks — stop paying full long-context memory bills for local heads.

## 09 · Deep Compression Autoencoders and Linear Attention Break Quadratic Vision Scaling
> Standard image self-attention slows down quadratically with resolution; stronger spatial compression, linear attention kernels, and coarse-to-fine scale prediction break that ceiling.

- **Why-Question:** Why do high-resolution image transformers slow down quadratically as image width doubles, and how do modern vision architectures break that wall?

### Explanation
Standard self-attention compares every image patch against every other patch. Doubling image width quadruples patch count and multiplies attention pairs sixteenfold, making high-resolution image and video generation painfully slow.

Three architectural shifts break quadratic scaling directly. Deep Compression Autoencoders (DC-AE) pack more spatial area into each latent token before attention ever runs. ReLU linear attention reorders matrix multiplications so cost scales linearly rather than quadratically. Finally, Visual Autoregression (VAR) predicts coarse-to-fine image scales in a handful of steps instead of generating pixels one by one in raster order.

- **What happens:** Stronger spatial compression, linear-time attention kernels, and coarse-to-fine scale prediction replace dense quadratic pixel-by-pixel vision models.
- **Why it works:** Cutting token count before attention shrinks quadratic cost by the square of compression, while linear kernels remove quadratic scaling altogether.
- **Why it breaks:** Waiting or movement limit: over-compressing spatial patches without strong residual decoders blurs fine text and thin edges.
- **How to prove it wrong:** Measure attention operations and wall-clock latency on high-resolution images across standard softmax, DC-AE, ReLU linear attention, and next-scale VAR.
- **Verified proof:** DC-AE, EfficientViT, SANA, and VAR established high-compression latents, linear attention, and coarse-to-fine prediction as the foundation of fast high-resolution vision.
- **Takeaway:** Shrink visual token count early, use linear attention for high-resolution maps, and generate coarse-to-fine scales rather than raster pixels.
- **Speaker note:** High-resolution vision efficiency comes from attacking quadratic scaling directly rather than waiting for faster GPUs.

## 10 · Soft Teacher Probabilities Transfer Hidden Class Structure With Zero Serving Cost
> Hard ground-truth labels discard how similar classes relate; temperature-softened teacher probabilities and train-only width augmentation transfer rich structure at zero test-time overhead.

- **Why-Question:** Why does a small student model learn far better from a large teacher's softened probability scores than from exact one-hot ground-truth labels?

### Explanation
A hard one-hot label states only the single winning class and assigns zero to every other category, throwing away all relational similarity. A large teacher model outputs soft probabilities revealing which neighboring classes look closely related and which are completely unrelated.

Raising softmax temperature smooths sharp peaks so that rich near-miss similarity structure flows cleanly into the student during training. Techniques like NetAug pair this with wider auxiliary branches active only during training, then discard the extra width at deployment so inference costs zero extra operations.

- **What happens:** Students train against temperature-softened teacher probabilities and temporary auxiliary training width that disappears completely at test time.
- **Why it works:** Soft probabilities reveal inter-class similarity structure that hard labels discard, guiding compact students to sharper decision boundaries.
- **Why it breaks:** Sample support limit: if the teacher is miscalibrated or biased on rare classes, distillation faithfully copies those teacher errors into the student.
- **How to prove it wrong:** Compare compact student accuracy trained on hard labels versus softened teacher probabilities and train-only width augmentation at identical serving cost.
- **Verified proof:** Hinton's knowledge distillation and MIT Han Lab's NetAug prove soft relational targets and train-only capacity lift tiny-model accuracy with zero serving overhead.
- **Takeaway:** Extract rich relational signal from soft teacher probabilities and train-only width augmentation so small deployment models stay fast and accurate.
- **Speaker note:** Hard labels throw away relational structure; soft teacher probabilities transfer it into tiny deployment models at zero inference cost.

## 11 · Sharded ZeRO-3 State and Deep Microbatch Pipelines Scale Training Across Large Clusters
> Replicating full optimizer states on every GPU hits memory walls immediately; sharding state via ZeRO/FSDP, using ring collectives, and deep microbatching keep clusters busy.

- **Why-Question:** Why does replicating a large model across dozens of GPUs fail immediately, and how do sharding and microbatching keep clusters busy?

### Explanation
Standard data parallelism keeps a complete copy of weights, gradients, and optimizer states on every single GPU, rapidly overflowing device memory on frontier models. Sharding optimizer states, gradients, and weights evenly across all cards (ZeRO-3 / FSDP) divides per-GPU memory linearly with cluster size.

Communication and pipeline idle bubbles create the next two bottlenecks. A central parameter server chokes when dozens of GPUs push updates simultaneously, whereas Ring All-Reduce balances bandwidth evenly across peer links. Likewise, splitting batches into many fine microbatches keeps pipeline stages filled rather than waiting idle during fill and drain.

- **What happens:** ZeRO-3 shards all training state across GPUs, Ring All-Reduce decentralizes gradient sums, and fine microbatching keeps pipeline stages filled.
- **Why it works:** Sharding eliminates redundant copies, ring collectives balance link bandwidth, and fine microbatches hide pipeline fill-and-drain delays.
- **Why it breaks:** Feedback or delay limit: slow interconnects or tiny batch sizes let communication latency dominate GPU compute time.
- **How to prove it wrong:** Measure per-GPU memory across ZeRO stages, ring versus central server bandwidth, and pipeline idle fraction across microbatch counts.
- **Verified proof:** DeepSpeed ZeRO, PyTorch FSDP, and Megatron-LM 3D parallelism established sharded state and deep microbatching as the backbone of large-scale training.
- **Takeaway:** Shard every redundant training state, use peer-to-peer ring collectives, and size microbatches deep enough to keep pipeline stages full.
- **Speaker note:** Distributed training efficiency is pure systems accounting: eliminate redundant copies, balance network links, and shrink pipeline bubbles.

## 12 · Disaggregated Serving, Gradient Compression, and 4-Bit Laptop Weights Close the Edge-to-Cloud Loop
> Separating bursty prompt prefill from steady token decode removes cloud jitter, while 4-bit quantization unlocks fast private inference directly on local laptops.

- **Why-Question:** Why does mixing long prompt prefill and single-token decode on the same GPU cause choppy reply delays, and how does 4-bit compression unlock fast local laptops?

### Explanation
Prompt prefill is compute-heavy and arrives in long bursts, while token decoding is memory-bound and needs steady short steps. When both share one GPU, a single long prompt stalls every other streaming user's reply. Disaggregating prefill and decode onto dedicated pools removes that interference and smooths token latency.

Bandwidth compression completes the stack from cloud to laptop. Over slow wide-area links, low-rank PowerSGD and delayed gradient accumulation hide network stalls during distributed training. On a consumer laptop with unified memory, shrinking weights from 16-bit to 4-bit cuts memory reads nearly fourfold — turning sluggish local decoding into crisp real-time speed.

- **What happens:** Cloud clusters separate prefill from decode pools and compress cross-site gradients, while local laptops run 4-bit quantized weights at full memory-bus speed.
- **Why it works:** Separating bursty compute from steady memory-bound decoding removes interference, and 4-bit weights cut laptop memory traffic nearly fourfold.
- **Why it breaks:** Waiting or movement limit: colocating heavy prefills with interactive decodes forces every streaming user to wait behind long prompts.
- **How to prove it wrong:** Measure token-to-token jitter under colocated versus disaggregated serving, and compare live local laptop decode speed at FP16 versus INT4.
- **Verified proof:** DistServe disaggregated serving, PowerSGD gradient compression, and 4-bit local engines (llama.cpp / MLX) prove bandwidth alignment governs both cloud and edge.
- **Takeaway:** Disaggregate bursty prefill from steady decode in the cloud, and use 4-bit quantization to unlock real-time AI directly on local laptops.
- **Speaker note:** Four-bit compression turns ordinary consumer unified memory into a fast private AI engine.

## 13 · Hardware-Aware Compression Will Shift Everyday AI Onto Private Local Devices Through 2031
> [3-5 Year Outlook] Between 2027 and 2031, outlier-safe 4-bit weights, paged sparse caches, and IO-aware kernels will move routine inference from cloud racks onto private local chips.

- **Why-Question:** Why will hardware-aligned compression deliver bigger cost and privacy gains than cloud GPU scaling alone over the next five years?

### Explanation
Cloud inference bills and regional electricity limits grow linearly with every daily user. Meanwhile, laptops, phones, and edge sensors already sit idle with fast unified memory and zero per-token cloud cost. Historically, models simply did not fit inside local memory and bandwidth budgets.

Over the next three to five years, 4-bit group quantization, structured sparsity, sink-and-retrieval caches, and IO-aware compilers will place capable models directly on personal hardware. Cloud clusters will specialize in heavy training and frontier bursts.

- **What happens:** Hardware-aligned compression stacks shift routine language and vision inference onto private local devices while reserving cloud clusters for frontier bursts.
- **Why it works:** Shrinking weight and cache bytes brings strong models cleanly inside consumer unified-memory and microcontroller SRAM budgets.
- **Why it breaks:** Boundary constraint: pushing compression past outlier-safe thresholds silently degrades rare reasoning edge cases unless calibrated on real tasks.
- **How to prove it wrong:** Compare total cost, privacy exposure, and task accuracy for local 4-bit quantized inference versus cloud APIs across everyday workloads.
- **Verified proof:** [3-5 Year Outlook] Grounded in MIT 6.5940 hardware-roofline scaling, TinyML SRAM engineering, and consumer unified-memory bandwidth trajectories.
- **Takeaway:** Design models and kernels directly for the memory hierarchy; efficiency is what turns frontier research into private, ubiquitous computing.
- **Speaker note:** Efficiency is no longer just about saving cloud dollars — it is what brings private AI onto every local device.
