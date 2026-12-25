# Efficient AI Computing from First Principles

> **Review Gate:** `review_status: "draft_awaiting_meaning_review"` | `claims_allowed: false` | **Anchor:** Efficient Deep Learning Computing (Song Han, MIT)

## 01 · Five Plain Steps Explain How Efficient AI Runs Fast on Real Chips
> Moving numbers across memory wires costs far more time and power than doing math; efficient AI shrinks data in regular shapes real chips speed up.

- **Why-Question:** Why does cutting half the math steps in a neural network often fail to speed up real hardware at all?

### Explanation
Modern AI chips run trillions of math steps every second, yet their main memory wires carry data much more slowly. While writing text for one user, a chip's math units sit nearly idle waiting for model weights to arrive from main memory. Cutting raw math counts without cutting memory traffic misses the real choke point.

This guide builds fast, lean AI in five plain steps. Step 1 checks whether memory wires or math speed limit your target chip. Step 2 removes weights only in regular blocks the chip can skip cleanly. Step 3 shrinks number precision while protecting rare giant spikes. Step 4 compresses saved word history and image patches so big inputs fit on real chips. Step 5 spreads training memory across many chips and separates long prompts from live replies.

- **What happens:** Engineers measure memory traffic, tiny on-chip fast memory limits, and rare number spikes before choosing how to shrink a model.
- **Why it works:** Attacking the real choke point — bytes moved per answer — turns smaller models into real clock speedups and lower power bills.
- **Why it breaks:** Any shrinking trick that adds messy pointer lookups or breaks regular memory blocks can run slower than the original model.
- **How to prove it wrong:** Ask a beginner to read these five steps and predict why deleting random weights often runs slower than keeping all weights.
- **Verified proof:** Hardware speed studies across tiny edge chips and huge cloud servers prove memory movement governs real speed far more than raw math counts.
- **Takeaway:** Count bytes moved across memory wires first; real speed comes from chip-aligned shrinking, never raw math counts alone.
- **Speaker note:** Once people see how idle chip math units sit waiting on memory wires, every efficient AI trick makes immediate sense.

## 02 · Working Inside Fast Local Chip Memory Cuts Slow Off-Chip Traffic Sharply
> Keeping temporary word-matching scores inside tiny fast on-chip memory stops repeated trips to slow main memory, speeding up chips without changing the math answer.

- **Why-Question:** Why does keeping intermediate attention scores inside tiny fast on-chip memory speed up chips sharply without removing a single math step?

### Explanation
Reading one word at a time does very little math for each byte fetched from slow main memory, leaving math units waiting idle. Standard attention makes that traffic jam worse by writing huge temporary score tables out to slow main memory and reading them right back a moment later.

Tiled fast attention changes memory order while keeping the exact same math result. It splits inputs into small blocks that fit completely inside the chip's tiny fast local memory. Each block updates running totals on the fly and writes only the final finished answer back to slow main memory.

- **What happens:** Tiled attention keeps temporary score tables inside fast local on-chip memory instead of bouncing them back and forth to slow main memory.
- **Why it works:** Cutting out repeated slow memory round trips slashes total bytes moved while keeping the final numerical answer exact.
- **Why it breaks:** If block sizes grow larger than the tiny local on-chip memory, data spills back to slow main memory and erases the speedup.
- **How to prove it wrong:** Measure total slow-memory bytes moved and real clock time on long text for standard attention versus fast tiled attention.
- **Verified proof:** Fast tiled attention methods proved that reordering memory access alone delivers major real chip speedups with exact math.
- **Takeaway:** Keep temporary work inside tiny fast local chip memory; skipping slow memory trips beats shaving math steps.
- **Speaker note:** Exact same math, far less slow memory traffic — that is the heart of memory-aware design.

## 03 · Regular Zero Patterns Speed Up Chips While Random Weight Removal Slows Them Down
> Deleting scattered random weights needs bulky location lists that break parallel reads; keeping exactly two weights out of every four lets real chips skip zeros at full speed.

- **Why-Question:** Why does deleting half the weights at random often make a neural network take more memory and run slower on a real chip?

### Explanation
When you turn random weights scattered across a table into zeros, the chip still needs extra location indices telling it where every surviving number sits. Those extra location pointers often take more memory than the deleted weights saved, and scattered memory reads break parallel chip bursts.

Structured two-of-four pruning follows one clean hardware rule: inside every row of four neighboring weights, keep exactly two. That regular pattern needs only two tiny bits to mark positions, shrinks memory cleanly, and lets built-in sparse chip circuits skip the zeros at full speed.

- **What happens:** Structured two-of-four pruning removes exactly two weights out of every four, matching hardware sparse circuits with tiny location tags.
- **Why it works:** Regular zero blocks remove bulky pointer tables and keep memory reads lined up for parallel speed.
- **Why it breaks:** Irregular scattered zeros break smooth memory bursts and force slow pointer chasing that runs slower than dense math.
- **How to prove it wrong:** Measure real memory size and run speed at fifty percent zeros for dense weights, random scattered zeros, and structured two-of-four blocks.
- **Verified proof:** Real server-chip benchmarks confirm structured two-of-four blocks deliver genuine speedups where random scattered pruning stalls.
- **Takeaway:** Remove weights only in regular shapes your target chip can skip natively; random scattered zeros waste memory on location tags.
- **Speaker note:** Chip alignment decides whether removing weights speeds you up or slows you down.

## 04 · Small-Group 4-Bit Scaling Protects Normal Weights From Rare Giant Spikes
> One giant weight stretches sixteen 4-bit steps too wide for thousands of normal neighbors; giving each tiny block its own scale restores sharp accuracy.

- **Why-Question:** Why does one single giant weight inside a layer ruin 4-bit accuracy for thousands of normal weights sitting next to it?

### Explanation
Four-bit whole numbers offer only sixteen discrete steps from smallest to largest. When one single scale stretches across an entire layer, one rare giant number forces those sixteen steps across a huge span. Thousands of normal smaller weights then collapse onto the same rounded step and lose precision.

Small-group scaling gives every tiny block of sixteen or thirty-two neighboring weights its own separate scale. A rare giant value inside one tiny group stretches only that small block, leaving every surrounding group tightly packed around its true values.

- **What happens:** Weights split into small neighboring blocks, each scaled independently into 4-bit numbers instead of sharing one coarse whole-layer scale.
- **Why it works:** Local scales wall off extreme numbers inside tiny blocks so normal weights keep full 4-bit detail.
- **Why it breaks:** Squeezing both tiny and giant numbers into sixteen shared buckets erases fine differences unless ranges are split locally.
- **How to prove it wrong:** Compare 4-bit rounding error and reply quality on spike-heavy weights under whole-layer scaling versus small-group scaling.
- **Verified proof:** Modern 4-bit weight compression methods proved small-group scaling is the core recipe for accurate 4-bit language models.
- **Takeaway:** Use small per-group scales for 4-bit weights so rare giant numbers never crush the accuracy of normal neighbors.
- **Speaker note:** Sixteen buckets cannot span tiny and giant numbers together — small group scales wall off spikes cleanly.

## 05 · Patch-by-Patch Running Fits Vision Models Inside Tiny Sensor Chips
> Early high-detail image layers overflow tiny edge memory even when weights fit in storage; running one small spatial patch at a time slashes peak working memory.

- **Why-Question:** Why do early layers of an image model crash tiny edge chips even when the model file easily fits in storage?

### Explanation
Tiny chips inside cameras, hearing aids, and factory sensors hold only a few hundred kilobytes of fast working memory. Even a small vision model builds giant high-detail image maps in its first three layers, overflowing working memory immediately when processed one full frame at a time.

Patch-by-patch execution runs one tiny image square through the first several memory-heavy layers at a time, stitching only the small low-detail results before running the rest of the network. Combined with a single weight-sharing master network, one training run adapts cleanly to dozens of diverse edge chips.

- **What happens:** Early memory-heavy image layers process one tiny patch at a time so peak working buffers stay inside tiny chip memory.
- **Why it works:** Peak working memory depends on patch area rather than full image area, cutting memory needs sharply with the exact same answer.
- **Why it breaks:** Crossing physical working-memory ceilings triggers hard crashes because tiny edge chips have no backup disk swap.
- **How to prove it wrong:** Measure peak working memory for full-frame running versus small-patch running on a tiny microcontroller budget.
- **Verified proof:** Tiny vision systems from Song Han's research lab ran full image recognition live inside 256-kilobyte chips via patch-by-patch scheduling.
- **Takeaway:** Run early image layers patch by patch to stay inside tiny edge memory, and share weights across diverse devices.
- **Speaker note:** Exact same model and exact same answer — changing from full frames to small patches opens up two-dollar edge chips.

## 06 · Balancing Number Spikes and Paging Saved History Cut Serving Cost Together
> Shifting spiky activation scales into smooth weights protects 4-bit accuracy, while paging saved word history on demand reclaims wasted empty memory for more users.

- **Why-Question:** Why do language models break under simple 4-bit activation rounding, and why do fixed-size history blocks waste over half of server memory?

### Explanation
Large language models push sharp numerical spikes into a few specific activation channels on every word. Rounding activations straight to low bits clips those spikes and ruins answers. Smooth balancing divides those hard channels down while multiplying matching weight columns up by the exact same factor — leaving the math identical while making both sides smooth to round.

At serving time, reserving one huge fixed block of memory for every user's longest possible reply leaves most reserved memory sitting empty. Paging saved word history breaks memory into small on-demand pages assigned only as new words arrive, reclaiming wasted space so far more users share one server.

- **What happens:** Smooth balancing shifts rounding difficulty from spiky activations onto smooth weights, while on-demand paging allocates tiny history blocks as words arrive.
- **Why it works:** Balanced ranges keep 4-bit answers sharp, and on-demand paging puts empty reserved memory to work for extra simultaneous users.
- **Why it breaks:** Pre-reserving giant fixed blocks for maximum reply lengths starves batch size and wastes expensive server memory.
- **How to prove it wrong:** Compare 4-bit accuracy before and after spike balancing, and compare wasted memory under fixed blocks versus on-demand paging.
- **Verified proof:** Smooth activation balancing and paged serving engines transformed real-world 4-bit accuracy and high-volume model serving.
- **Takeaway:** Balance activation spikes mathematically before rounding, and page saved word history dynamically so many users share every gigabyte.
- **Speaker note:** Balancing fixes 4-bit precision mathematically; on-demand paging fixes server memory waste structurally.

## 07 · Freezing 4-Bit Base Weights With Tiny Adapters Fits Custom Training on One Card
> Full retraining stores huge extra optimizer copies for every weight; freezing 4-bit base weights and training tiny side adapters fits large-model tuning on a single card.

- **Why-Question:** Why does retraining a large language model normally take an eight-chip server, and how can tiny side adapters run it on one workstation card?

### Explanation
Full retraining stores far more than the model weights alone. For every single weight, standard trainers keep full-precision master copies, update steps, and two running averages — multiplying memory needs many times over and forcing expensive multi-chip servers.

Low-rank adapters freeze the big base model and train tiny side matrices next to it, dropping trainer memory for ninety-nine percent of the weights. Compressing the frozen base weights into 4-bit numbers shrinks memory even further so one workstation card can tune a huge model.

- **What happens:** Base model weights stay frozen in 4-bit storage while tiny side adapter tables learn task-specific updates.
- **Why it works:** Freezing base weights wipes out extra trainer memory for almost every weight, fitting tuning onto one card.
- **Why it breaks:** Tiny side adapters struggle when a brand-new field demands broad factual knowledge missing from the frozen base model.
- **How to prove it wrong:** Compare exact training memory and task accuracy across full retraining, 16-bit side adapters, and 4-bit frozen base plus adapters.
- **Verified proof:** Low-rank and 4-bit adapter studies proved frozen compressed base models plus tiny adapters match full retraining on standard tasks using one card.
- **Takeaway:** Freeze 4-bit base weights and train tiny side adapters whenever your task stays close to what the base model already knows.
- **Speaker note:** Dropping extra trainer copies on frozen 4-bit weights is what brought custom tuning down from server racks to one card.

## 08 · Pinning Opening Words and Splitting Head Jobs Slashes Long-Document Memory
> Dropping the very first words of a long chat breaks attention math; pinning those opening anchor words and keeping full history only on lookup heads cuts memory sharply.

- **Why-Question:** Why does dropping the very first few words of a long conversation break language model quality even when those opening words look unimportant?

### Explanation
Because attention scores across all visible words must always add up to one, models park leftover attention weight on the very first few words of a text. If a sliding window drops those opening words once a chat grows long, leftover weight spills wildly onto recent words and output breaks down.

Head-splitting studies revealed a second huge saving. Only a small share of attention heads actually look far back to fetch old facts, while most heads track nearby grammar plus those opening anchor words. Keeping full long history strictly on lookup heads slashes memory and data reads dramatically.

- **What happens:** Attention heads split into full-history lookup heads and lean local heads that keep only opening anchor words plus a short recent window.
- **Why it works:** Pinning opening anchor words keeps attention math steady while cutting memory reads on the majority of heads that only look nearby.
- **Why it breaks:** Saving full long-document history on local grammar heads wastes most of your long-context memory bandwidth.
- **How to prove it wrong:** Compare memory size and long-document fact lookup for dense full history versus pinned-anchor split heads.
- **Verified proof:** Streaming anchor-word and split-head studies from Song Han's lab proved pinning opening words stabilizes endless chats while cutting long-document memory sharply.
- **Takeaway:** Pin opening anchor words and spend full long-document memory strictly on lookup heads.
- **Speaker note:** Most attention heads only look at nearby words plus opening anchors — stop paying full long-document memory bills for local heads.

## 09 · Stronger Image Compression and Linear Attention Break Slow High-Resolution Vision
> Standard image attention slows down sharply as picture width doubles; packing pixels tighter, using linear attention, and building images from coarse to fine breaks that wall.

- **Why-Question:** Why do high-detail image models slow down sixteen times faster whenever picture width doubles, and how do newer vision designs break that wall?

### Explanation
Standard attention compares every image patch against every other patch. Doubling picture width creates four times as many patches and sixteen times as many pairs to compare, making crisp high-resolution image generation painfully slow.

Three clean shifts break that wall directly. Deeper image encoders pack larger patches into each compact token before attention runs. Linear attention reorders matrix steps so cost grows smoothly in a straight line instead of exploding. Finally, coarse-to-fine scale prediction builds an image in a handful of sharpening steps instead of drawing one pixel after another.

- **What happens:** Deeper patch compression, straight-line attention math, and coarse-to-fine sharpening replace slow pixel-by-pixel image generation.
- **Why it works:** Cutting patch counts early shrinks attention pairs by the square of compression, and straight-line math removes quadratic blowup completely.
- **Why it breaks:** Compressing image patches too hard without strong decoders blurs tiny letters and sharp edges.
- **How to prove it wrong:** Measure real clock time and visual sharpness on large images across standard attention, deep patch encoders, linear attention, and coarse-to-fine scaling.
- **Verified proof:** Modern fast vision models proved deeper compression, linear attention, and coarse-to-fine scaling generate crisp high-detail images in a fraction of the time.
- **Takeaway:** Shrink visual patch counts early, use linear attention on large maps, and generate images from coarse to fine instead of pixel by pixel.
- **Speaker note:** Fast high-detail vision comes from fixing quadratic pair explosions directly rather than waiting for faster chips.

## 10 · Soft Teacher Scores Teach Small Models Hidden Structure at Zero Serving Cost
> Single right-or-wrong labels throw away how similar classes relate; softened teacher scores and training-only extra width teach small models far better with zero extra serving cost.

- **Why-Question:** Why does a small student model learn far better from a large teacher's softened probability scores than from plain right-or-wrong answer labels?

### Explanation
A plain hard label names only the single winning class and sets every other choice to zero, throwing away every hint about how classes relate. A large teacher model outputs soft scores showing which neighboring classes look closely related and which look completely different.

Smoothing those teacher scores exposes rich near-miss structure so a compact student draws much cleaner boundaries. Adding temporary wider helper branches only during training — and throwing those helper branches away before shipping — boosts tiny-model accuracy while keeping final serving cost at zero overhead.

- **What happens:** Small student models train on softened teacher probabilities and temporary training-only width that disappears completely before deployment.
- **Why it works:** Soft scores carry class similarity clues that hard labels drop, guiding small models to sharper real-world decisions.
- **Why it breaks:** If the large teacher holds systematic mistakes or biases on rare items, the student copies those errors faithfully.
- **How to prove it wrong:** Compare small-model accuracy trained on plain hard labels versus softened teacher scores and training-only width at identical serving speed.
- **Verified proof:** Knowledge-transfer and training-only width studies prove soft relational targets lift tiny-model accuracy with zero extra serving compute.
- **Takeaway:** Train small deployment models on soft teacher scores and training-only width so shipping speed stays fast and lean.
- **Speaker note:** Hard labels throw away similarity clues; soft teacher scores pass that structure into tiny deployment models for free at serving time.

## 11 · Splitting Training Memory Across Chips and Deep Pipelines Scales Big Training Cleanly
> Copying full trainer memory onto every chip runs out of room fast; splitting state evenly across chips, using ring links, and feeding many small chunks keeps big clusters busy.

- **Why-Question:** Why does copying a huge model onto dozens of server chips fail right away, and how do memory splitting and small chunks keep clusters busy?

### Explanation
Basic multi-chip training keeps a complete copy of all weights, update steps, and running averages on every chip, rapidly overflowing chip memory on huge models. Splitting all three pieces evenly across every chip divides memory per chip cleanly as clusters grow.

Network traffic and pipeline waiting create the next two walls. A single central server chokes when dozens of chips send updates at once, whereas passing sums around a peer-to-peer ring balances every link evenly. Feeding many small chunks through multi-chip stages also shrinks idle waiting time during pipeline startup and finish.

- **What happens:** Training state splits evenly across chips, peer rings share network sums cleanly, and many small chunks keep pipeline stages full.
- **Why it works:** Splitting removes duplicate copies, ring passing balances link traffic, and small chunks hide pipeline startup and drain delays.
- **Why it breaks:** Slow network cables or tiny batches let waiting for network sync take longer than doing math.
- **How to prove it wrong:** Measure memory per chip under full copies versus split state, ring versus central server speed, and idle pipeline time across chunk counts.
- **Verified proof:** Large-scale open training frameworks established evenly split state, ring collectives, and deep chunk pipelines as the backbone of multi-chip training.
- **Takeaway:** Split duplicate training memory across chips, balance network links with peer rings, and feed enough chunks to keep every stage busy.
- **Speaker note:** Multi-chip training speed is plain systems accounting: cut duplicate copies, balance network links, and shrink idle pipeline gaps.

## 12 · Separating Long Prompts From Live Replies and 4-Bit Laptop Weights Close Cloud-to-Edge Speed
> Mixing heavy prompt reading with live word-by-word replies on one chip causes choppy stalls; separating them smooths cloud speed, while 4-bit weights make local laptops fast.

- **Why-Question:** Why does mixing long prompt reading and live word-by-word replies on the same chip cause choppy waits, and how do 4-bit weights make laptops fast?

### Explanation
Reading a long prompt burns heavy math in one burst, while writing replies one word at a time needs quick, steady memory reads. When both jobs share one chip, a single long user prompt freezes every other user's live reply stream. Splitting prompt reading and live replies onto separate server pools removes those stalls completely.

Bandwidth shrinking finishes the picture from cloud to personal computer. Over slow long-distance links, low-rank update compression hides network wait time during training. On an ordinary laptop with shared memory, shrinking weights from 16-bit to 4-bit cuts memory traffic nearly four times — turning sluggish local replies into crisp real-time reading speed.

- **What happens:** Cloud clusters separate prompt reading from live reply pools, while local laptops run 4-bit weights at full memory-bus speed.
- **Why it works:** Splitting bursty prompt math from steady reply reads stops interference, and 4-bit weights slash laptop memory traffic nearly fourfold.
- **Why it breaks:** Running heavy prompt bursts on the same chip as live replies forces every waiting user to stall behind long prompts.
- **How to prove it wrong:** Measure reply-time steadiness under shared versus separated pools, and compare live laptop reading speed at 16-bit versus 4-bit weights.
- **Verified proof:** Separated serving engines and local 4-bit laptop runners prove memory-wire alignment governs real speed in both clouds and personal devices.
- **Takeaway:** Separate heavy prompt reading from live replies in the cloud, and use 4-bit weights to run fast private AI directly on laptops.
- **Speaker note:** Four-bit shrinking turns ordinary laptop memory into a fast, private personal AI engine.

## 13 · Chip-Aligned Compression Will Move Everyday AI Onto Private Local Devices Through 2031
> [3-5 Year Outlook] Between 2027 and 2031, safe 4-bit weights, paged history, and fast local math routines will shift daily AI from cloud bills onto private personal chips.

- **Why-Question:** Why will chip-aligned shrinking bring bigger cost and privacy wins than simply building larger cloud clusters over the next five years?

### Explanation
Cloud serving bills and local power limits climb with every daily user. Meanwhile, laptops, phones, and edge sensors already sit on desks with fast local memory and zero per-word cloud fees. In the past, strong models simply could not fit inside local memory and wire speed.

Over the next three to five years, 4-bit small-group weights, structured zero blocks, split word history, and fast local memory tiling will work together. They will place strong reasoning and vision models straight onto personal devices, saving cloud racks for heavy training and peak bursts.

- **What happens:** Chip-aligned shrinking moves daily language and vision work onto private personal devices while keeping cloud clusters for heavy training.
- **Why it works:** Cutting weight and history bytes brings strong models cleanly inside everyday laptop memory and tiny edge chip ceilings.
- **Why it breaks:** Pushing compression past spike-safe limits quietly hurts hard reasoning edge cases unless tested on real tasks.
- **How to prove it wrong:** Compare total cost, privacy risk, and task accuracy for local 4-bit running versus cloud services across daily work.
- **Verified proof:** [3-5 Year Outlook] Grounded in real chip memory-wire limits, tiny-chip vision scheduling, and personal laptop memory speeds.
- **Takeaway:** Shape models directly around the chip's memory layers — real efficiency is what makes private local AI possible.
- **Speaker note:** Efficiency is no longer just about smaller cloud bills — it is what puts private AI straight onto every personal device.
