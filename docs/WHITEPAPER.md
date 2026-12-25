# Moving Stored Weights and Intermediate Notes Over Memory Wires Caps AI Speed Long Before Math Units Fill Up

- **Course:** MIT 6.5940 TinyML & Efficient AI Computing
- **Status:** `review_status: draft_awaiting_meaning_review` · `claims_allowed: false`
- **Primary Evidence:** Local surveys in `research/deep-surveys/` and reproducible Python simulations in `data/exports/lab-verification-results.json`

Why do fast AI chips sit more than 99% idle while writing one word at a time, and how do twelve verified hardware-aware methods cut memory movement, storage waste, and cluster stalls across microcontrollers, laptops, and 64-GPU clusters?

---

## 1. Executive Thesis & Physical Limits

Every slowdown in modern AI systems traces back to one of four physical limits verified across our 12 deterministic labs:

1. **Waiting on Memory & Network Wires (`waiting_or_movement`):** Moving billions of stored weights, saved chat notes, or gradient arrays across memory buses or datacenter links takes far longer than multiplying numbers inside on-chip math units.
2. **Rounding Away Signal (`information`):** Shrinking numbers from 32 or 16 bits down to 4 bits cuts wire traffic fourfold, but a single large spike stretches a shared scale and crushes normal values to zero.
3. **Hard Storage Walls (`boundary_constraint`):** Small chips such as 256 KB microcontrollers have no external main memory; early high-resolution image layers overflow working memory even when static weights fit in 1 MB permanent storage.
4. **Cluster Queues & Sample Starvation (`feedback_or_delay`, `sample_support`):** Multi-GPU pipelines stall in idle bubbles when microbatches are too few, central parameter servers choke as worker count grows, and tiny models underfit when trained only on hard one-hot labels.

---

## 2. The Memory-Wire Wall & Single-Chip Execution (`Lab 01` – `Lab 04`)

### 2.1 Why Fast Chips Wait on Wires (`Lab 01`)
On an H100-class chip (`989 trillion math steps per second` 16-bit peak compute, `3.35 TB/s` main memory bandwidth), the balance point sits at **`295.22` math operations per byte** carried. When writing a reply one word at a time (`B = 1`), the chip reads all stored weights to perform a single vector-matrix multiply (`~1.0` math operation per byte), leaving math units at **`0.34%` utilization** (`99.66%` idle). Batching `B = 512` prompts crosses the balance point to **`100.0%` utilization**. For attention layers at sequence length `4,096`, keeping tiles inside fast on-chip scratchpad memory instead of writing `N × N` score tables to main memory cuts main-memory traffic **`17.0×`** (`68.0 MB` down to `4.0 MB`).

### 2.2 Why Deleting Individual Weights Backfires (`Lab 02`)
Deleting 50% of individual weights across scattered positions forces the chip to store bulky column-index pointer tables. On a `4096 × 4096` 16-bit weight matrix (`32.0 MB` dense), 50% unstructured CSR storage balloons to **`48.02 MB`** and slows effective execution to **`0.91×`**. Restricting zeros to hardware-aligned **2:4 blocks** (two non-zeros per four contiguous weights, tracked with a 2-bit mask) shrinks storage to **`18.0 MB`** and delivers **`1.72×`** effective speedup.

### 2.3 Why Grouping Isolates Outliers in 4-Bit Arithmetic (`Lab 03`)
When `50×` weight spikes appear inside a layer, whole-array 4-bit rounding stretches one shared scale across every number and produces **`0.25027` MSE**. Dividing weights into small groups of `G = 32` drops error to **`0.13045`**, and `G = 16` drops error to **`0.07159`** (**`3.5×` error reduction**) because each rare spike only widens its own 16-number group.

### 2.4 Why Spatial Patching Fits Vision Inside 256 KB (`Lab 04`)
An early MobileNetV2 layer on a full image frame needs **`1,568.0 KB`** of live working memory—more than six times larger than a **`256.0 KB`** microcontroller working-memory budget. Slicing the early high-resolution stages into **`4 × 4` spatial patches** drops peak working memory **`12.25×`** to **`128.0 KB`**, fitting inside `256 KB`. Meanwhile, training one weight-sharing supernet instead of 20 separate per-device searches cuts training cost **`16.67×`**.

---

## 3. Language Model Memory, Long Context & Adaptation (`Lab 05` – `Lab 07`)

### 3.1 Migrating Activation Spikes and Paging Saved Notes (`Lab 05`)
In large language models, roughly 1% of activation channels carry `50×–100×` spikes. Shifting scale from activations onto matching weights (`outlier-smoothing rounding`) cuts 4-bit rounding error **`28.82×`** (`0.08704` down to `0.00302`). In serving, reserving one contiguous max-length buffer per user wastes **`64.65%`** of saved-note memory on unused future slots. Splitting saved notes into 16-word non-contiguous blocks (`PagedAttention`) drops waste to **`1.11%`** and lifts concurrent batch capacity **`2.8×`**.

### 3.2 Fitting 32B Model Adaptation on a Single 48 GB GPU (`Lab 06`)
Updating all weights of a 32B model with 32-bit Adam optimizer states requires **`512.0 GB`** (`16 bytes/parameter`). Freezing the base weights in 16-bit floats with thin low-rank adapters (`LoRA`) drops memory to **`66.6 GB`**. Freezing the base weights in 4-bit NormalFloat (`QLoRA`) drops total state **`25.4×`** to **`20.2 GB`**, fitting on a single `48 GB` GPU with zero extra inference delay once merged.

### 3.3 Pinning Opening Sink Words for 128k Context (`Lab 07`)
At `131,072` words (`128k` context), dense saved key-value history consumes **`16.0 GB`** per single conversation. Because softmax probabilities must sum to one, evicting the opening four words collapses output quality. Pinning `4` opening sink words plus a local window for `75%` streaming heads while keeping full history only for `25%` retrieval heads (`DuoAttention` / `LServe`) cuts saved-note memory and decode wire reads **`3.91×`** (`16.0 GB` down to **`4.09 GB`**).

---

## 4. Visual Generation, Tiny Capacity & Cluster Scaling (`Lab 08` – `Lab 12`)

| Lab | Mechanism Verified | Baseline Metric | Improved Metric | Net Gain | Fundamental Limit |
|---|---|---:|---:|---:|---|
| `Lab 08` | `32×` DC-AE spatial compression (`1024px`) | `16,384` patches | `1,024` patches | `256×` fewer attention pairs | `feedback_or_delay` |
| `Lab 09` | Soft teacher scores (`T = 4`) & `NetAug` | `0.0` bits (hard labels) | `1.798` bits (`44.07%` cousin mass) | `0.0%` test-time overhead | `sample_support` |
| `Lab 10` | `ReLU` linear attention & `VAR` scale steps | `2,147.48M` ops / `1,024` steps | `33.55M` ops / `10` steps | `64.01×` ops / `102.4×` steps | `waiting_or_movement` |
| `Lab 11` | `ZeRO-3` (`64` GPUs, `70B`), Ring All-Reduce, `m=48` | `1,120.0 GB` / `63.64%` bubble | `17.5 GB` / `12.73%` bubble | `64×` mem / `65.02×` vs. PS | `feedback_or_delay` |
| `Lab 12` | `PowerSGD` (`r=4`), `1-Bit`, `DGA` (`D=4`), Disagg PD, `4-bit` laptop | `55.0 ms` TPOT / `12.31` words/s | `22.0 ms` TPOT / `44.44` words/s | `512×` grad / `5.0×` WAN / `3.61×` decode | `waiting_or_movement` |

---

## 5. Governance & Evidence Boundaries

- All numeric claims in this whitepaper come exclusively from inspected MIT 6.5940 Fall 2026 lecture texts (`raw-material/slides/text/lec-01.txt` through `lec-22.txt`) and the 12 deterministic deterministic math models in `data/exports/lab-verification-results.json`.
- Guest Lectures I and II (Lectures 20–21) remain placeholder links on the official course schedule as of Dec 2, 2026; no uninspected guest-lecture numbers are included.
- `review_status: draft_awaiting_meaning_review` and `claims_allowed: false` remain enforced until human Meaning Review completes.
