# mit-65940-efficient-ai-concepts-research — Collection: raw-material

> Auto-compiled by Signal-Desk Backfill Engine (`2026-12-28`) | Files: 117

## Source: `raw-material/frontier-sources/efficient-inference-memory-and-agentic-ecosystem-2026.md`

---
source_id: "frontier:efficient-inference-memory-and-agentic-ecosystem-2026"
title: "Runtime Activation/KV Memory OOM, LLM Quantization Trilogy, and MIT HAN Lab Ecosystem (Nov-Dec 2026)"
authors: ["Song Han", "Jia-Bin Huang", "Pallavi A.", "Zhijian Liu", "Lucas Liebenwein"]
year: 2026
primary_sources:
  - "raw-material/uploaded/linkedin/2026-12-08-song-han-351914549249.md"
  - "raw-material/uploaded/linkedin/2026-11-25-jia-bin-huang-049205772288.md"
  - "raw-material/uploaded/linkedin/2026-11-26-pallavi-a-678641602560.md"
  - "raw-material/uploaded/linkedin/2026-11-18-pallavi-a-121317036032.md"
inspection_scope: "complete_source_read"
review_status: "draft_awaiting_meaning_review"
claims_allowed: false
---

# Runtime Activation/KV Memory OOM and Efficient Agentic Inference (2026)

## 1. Weight Footprint vs. Live Runtime Memory (`[Practitioner Post]`)
- Fitting model weights into GPU memory does not prevent Out-Of-Memory (OOM) crashes once requests arrive: live activation buffers, KV-cache pages, and concurrent request batches consume the remaining High-Bandwidth Memory (HBM).
- Inference engineering has shifted from weight-only sizing to end-to-end activation, KV-cache, and batch-concurrency budgeting.

## 2. Efficient Agentic Economy and Quantization Foundations
- MIT HAN Lab alumni (Zhijian Liu and Lucas Liebenwein, Inco AI; Song Han Dec 8, 2026) focus on lowering per-agent inference cost for high-frequency agentic loops.
- Jia-Bin Huang's *LLM Quantization Trilogy* (Nov 25, 2026) systematizes number formats, K-means/group scaling, outlier smoothing, and deployment constraints.

## Source: `raw-material/frontier-sources/fastgen-causal-pdd-streaming-diffusion-2026.md`

---
source_id: "frontier:fastgen-causal-pdd-streaming-diffusion-2026"
title: "FastGen-Causal Parallel Decoding Distillation (PDD) and 8-NFE Video Generation (Dec 2026)"
authors: ["Julius Berner", "Ying Shen", "Chao Liu", "Arash Vahdat", "Lev Novitskiy", "NVIDIA Research"]
year: 2026
primary_sources:
  - "raw-material/uploaded/linkedin/2026-12-17-julius-berner-767943528448.md"
  - "raw-material/uploaded/linkedin/2026-12-17-ying-shen-825476046849.md"
  - "raw-material/uploaded/linkedin/2026-12-09-lev-novitskiy-399062618113.md"
  - "https://arxiv.org/abs/2612.27215"
  - "https://github.com/NVlabs/fastgen"
  - "https://research.nvidia.com/labs/genair/causal-pdd/"
inspection_scope: "complete_source_read"
review_status: "draft_awaiting_meaning_review"
claims_allowed: false
---

# FastGen-Causal Parallel Decoding Distillation (PDD) (Dec 2026)

## 1. Core Mechanisms (`[Published Paper / Practitioner Post]`)
- **Speed (4-step single-stage distillation):** Pairs a causal teacher (preserving per-chunk diversity) with a bidirectional teacher (supervising joint multi-chunk quality) to distill a 4-step student streaming at **16 frames per second (fps)** on a single NVIDIA GB300 GPU.
- **Memory (>70% KV-cache reduction):** Learns to compress KV caches and retrieve relevant scene context on viewpoint revisits, cutting rollout memory by **over 70%** while preserving visual consistency when cameras revisit earlier locations.
- **Exposure bias mitigation:** Trains the student on its own generated rollout history across staggered training windows so errors do not compound over long horizons.

## 2. Benchmarks and Adoption
- Ranked **#1 among open-source models** on WBench navigation, WorldMemBench revisit tests, and VBench diversity metrics (`arXiv:2612.27215`).
- Kandinsky 6.0 adopted FastGen Parallel Decoding Distillation to train an **8-step (8 NFE)** video model (Dec 9, 2026).

## Source: `raw-material/frontier-sources/nvfp4-activations-flipquant-razer-2026.md`

---
source_id: "frontier:nvfp4-activations-flipquant-razer-2026"
title: "Native FP4 Activations vs. W4A16 Dequant Overhead, FlipQuant MIXFP4, and RaZeR (Nov-Dec 2026)"
authors: ["Mehmet Gokce", "Cheng-Shian Yeh", "Yuzong Chen"]
year: 2026
primary_sources:
  - "raw-material/uploaded/linkedin/2026-12-19-mehmet-g-k-e-044211961857.md"
  - "raw-material/uploaded/linkedin/2026-11-17-cheng-shian-yeh-130825678848.md"
  - "raw-material/uploaded/linkedin/2026-12-06-yuzong-chen-319517478912.md"
  - "https://arxiv.org/abs/2611.18769"
  - "https://github.com/MehmetGoekce/nemotron-nvfp4"
  - "https://github.com/brian030128/flipquant"
inspection_scope: "complete_source_read"
review_status: "draft_awaiting_meaning_review"
claims_allowed: false
---

# Native FP4 Activations vs. W4A16 Dequant Overhead, FlipQuant MIXFP4, and RaZeR (2026)

## 1. W4A16_NVFP4 vs. True W4A4 NVFP4 in Production Prefill (`[Practitioner Post]`)
- Measured by Mehmet Gokce (Dec 19, 2026) on identical 52-layer, 128-expert, 6-active-expert Nemotron 3 architectures on the same GPU and vLLM version:
  - **Nemotron 3.5 Lightning (`W4A16_NVFP4`):** Stores 4-bit weights but keeps activations in 16-bit, running through Marlin 16-bit math. Overall prefill ran **~15% slower than BF16**, and MoE experts took **106.9 ms** on an 8,192-token prefill (versus **78.1 ms** in BF16).
  - **Nemotron 3 Nano (`NVFP4` W4A4):** Quantizes both weights and activations to 4-bit so native FP4 tensor cores execute directly. MoE experts dropped to **26.5 ms** (nearly **3x faster** than BF16 experts and **1.5x–1.7x faster** overall prefill), with no significant quality difference on 500 GSM8K and 500 MMLU-Pro items.
- **Verification check:** Inspect `hf_quant_config.json` (`NVFP4` vs. `W4A16_NVFP4`) and benchmark prefill against BF16 before shipping.

## 2. FlipQuant: Gradient-Guided Hardware-Native MIXFP4 (`arXiv:2611.18769`)
- Selects between two 4-bit formats per Matrix Multiply-Accumulate (MMA) weight tile (16x64): `E2M1` (wider 12x dynamic range for outlier-heavy blocks) or `E0M3` (uniform grid for flat blocks), learned via end-to-end Kullback-Leibler (KL) distillation against a BF16 teacher.
- **Measured results `[Published Paper / Practitioner Post]`:** Closes **42.5%** of NVFP4's perplexity gap to BF16 on average across 6 language models and 2 corpora (versus 13.3% for FourOverSix), with **1.7%–1.9%** median GEMM overhead on Blackwell SM100 and SM120 GPUs.

## 3. RaZeR (NeurIPS 2026)
- Improves NVFP4 quantization accuracy with zero additional memory cost beyond standard NVFP4 storage.

## Source: `raw-material/slides/text/lec-01.txt`

--- Slide 1 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Image generated by SANA
Song Han
TinyML and Efficient AI Computing
https://eﬃcientml.ai
Associate Professor, MIT
Distinguished Scientist, NVIDIA
@SongHan_MIT

--- Slide 2 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Song Han
2
•Ph.D. from Stanford University, 
advised by Prof. Bill Dally
•Deep Compression (best paper 
award of ICLR) 
•EIE (top5 cited paper in 50 years 
of ISCA)
•B.S. from Tsinghua 
University
•Cofounder of DeePhi 
(now part of AMD)
•Cofounder of OmniML 
(now part of NVIDIA)
•Associate Professor, MIT EECS
•AWQ (best paper award of MLSys)
•MIT Technology Review: 35 Innovators 
under 35
•NSF Career Award
•IEEE “AIs 10 to Watch: The Future of 
AI” Award
•Sloan Research Fellowship

--- Slide 3 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Model Compression and Efficient AI
Bridges the Gap between the Supply and Demand of Computation
3
Model compression 
bridges the gap.
0.01
0.1
1
10
100
1000
10000
2017 2018 2019 2021 2022 2023 2025 2026
Model Size
GPU Memory
GPT
0.11B
MegatronLM
8.3B
GPT-2
1.5B
BERT
0.34B
Transformer
0.05B
GPT-3
175B
MT-NLG 
530B
GPT-MoE-1.8T*
1800B
Grok-3
2700B
P100
16GB
V100
32GB
TPUv3
32GB
A100
40GB
A100 
80GB
B200 
192GBTPUv5p 
96GB
R200 
288GBTPUv7 
192GB
Model Size (#Params in Billion)

--- Slide 4 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Model Compression and Efficient AI
Bridges the Gap between the Supply and Demand of AI Computing
4

--- Slide 5 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Pruning and Sparsity: 
5
Quickly increased since 2015, including both algorithms and systems. 
2:4 sparsity is supported in NVDIA Ampere Sparse Tensor Core 
Source: https://github.com/mit-han-lab/pruning-sparsity-publications

--- Slide 6 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Deep Learning is Everywhere
6
MultimodalLanguageVision
Image source: 1, 2, 3
But they are computationally costly 
How to make them light-weighted and fast?

--- Slide 7 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Deep Learning is Everywhere
7
MultimodalLanguageVision
Image source: 1, 2, 3
But they are computationally costly 
How to make them light-weighted and fast?

--- Slide 8 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Deep Learning for Image Classification
DNNs achieve super-human classiﬁcation accuracy on ImageNet
8
2010 2011 2012 
(AlexNet)
2013 2014 
(GoogLeNet)
2015 
(ResNet)
2016 2017 
(SENet)
Human
5.1
2.3
3.0
3.6
6.7
11.7
16.4
25.8
28.2
Deep Learning
Image Classiﬁcation
ImageNet Contest Winning Entry: Top 5 Error Rate (%)

--- Slide 9 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
High accuracy comes at the cost of high computation
9
Model Compression and Hardware Acceleration for Neural Networks: A Comprehensive Survey [Deng et al., IEEE 2020]
Efficient Image Classification
0 1 2 3 4 5 6 7 8 9
MACs (Billion)
69
71
73
75
77
79
81ImageNet Top-1 accuracy (%)
2M 4M 8M
Handcrafted
16M
AutoML
32M 64M
IGCV3-D
MobileNetV1 (MBNetV1)
InceptionV2
DenseNet-121
DenseNet-169
ResNet-50
ResNetXt-50
InceptionV3
DenseNet-264
DPN-92
ResNet-101
Xception
ResNetXt-101
Model Size

--- Slide 10 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Neural architecture search reduces the computational cost
10
Once-for-All: Train One Network and Specialize it for Eﬃcient Deployment [Cai et al., ICLR 2020]
Efficient Image Classification
0 1 2 3 4 5 6 7 8 9
MACs (Billion)
69
71
73
75
77
79
81ImageNet Top-1 accuracy (%)
2M 4M 8M
Handcrafted
16M
AutoML
32M 64M
→→The higher the better
The lower the better
Once-for-All (ours)
EﬃcientNet
ProxylessNAS
MBNetV3
AmoebaNet
MBNetV2
PNASNet
ShuﬄeNet
DARTS
IGCV3-D
MobileNetV1 (MBNetV1)
NASNet-A
InceptionV2
DenseNet-121
DenseNet-169
ResNet-50
ResNetXt-50
InceptionV3
DenseNet-264
DPN-92
ResNet-101
Xception
ResNetXt-101
14x less computation
Model Size 
595M MACs 
80.0% Top-1

--- Slide 11 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Eﬃcient deep learning enables daily life application on mobile phones
11
Image Classiﬁcation
 Photo Tags (on iPhone)
Efficient Image Classification

--- Slide 12 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Efficient Image Recognition on Phones
Eﬃcient deep learning enables daily life application on mobile phones
12
Recognizing People i

## Source: `raw-material/slides/text/lec-02.txt`

--- Slide 1 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Image generated by SANA
EfficientML.ai Lecture 02: 
Basics of Neural Networks
Song Han
Associate Professor, MIT
Distinguished Scientist, NVIDIA
@SongHan_MIT

--- Slide 2 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Deep Learning Continues to Scale
The demand of computation grows exponentially
2
0.01
0.1
1
10
100
1000
10000
2017 2018 2019 2021 2022 2023 2025 2026
Model SizeGPT
0.11B
MegatronLM
8.3B
GPT-2
1.5B
BERT
0.34B
Transformer
0.05B
GPT-3
175B
MT-NLG 
530B
GPT-MoE-1.8T*
1800B
Grok-3
2700B
Model Size (#Params in Billion)

--- Slide 3 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Problem: DL Models Outgrow Hardware
Moore’s Law: 2x every 2 years; DL models: 4x every 2 years
3
0.01
0.1
1
10
100
1000
10000
2017 2018 2019 2021 2022 2023 2025 2026
Model Size
GPU Memory
GPT
0.11B
MegatronLM
8.3B
GPT-2
1.5B
BERT
0.34B
Transformer
0.05B
GPT-3
175B
MT-NLG 
530B
GPT-MoE-1.8T*
1800B
Grok-3
2700B
P100
16GB
V100
32GB
TPUv3
32GB
A100
40GB
A100 
80GB
B200 
192GBTPUv5p 
96GB
R200 
288GBTPUv7 
192GB
Model Size (#Params in Billion)

--- Slide 4 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Efficient Deep Learning Techniques are Essential
Bridges the Gap between the Supply and Demand of Computation
4
Model compression 
bridges the gap.
0.01
0.1
1
10
100
1000
10000
2017 2018 2019 2021 2022 2023 2025 2026
Model Size
GPU Memory
GPT
0.11B
MegatronLM
8.3B
GPT-2
1.5B
BERT
0.34B
Transformer
0.05B
GPT-3
175B
MT-NLG 
530B
GPT-MoE-1.8T*
1800B
Grok-3
2700B
P100
16GB
V100
32GB
TPUv3
32GB
A100
40GB
A100 
80GB
B200 
192GBTPUv5p 
96GB
R200 
288GBTPUv7 
192GB
Model Size (#Params in Billion)

--- Slide 5 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Lecture Plan
Today we will:
1.Review the terminology of neural networks
•Neuron, Synapses, Activation, Feature, Weight, Parameter, etc
2.Review popular building blocks in a neural network
•Fully-Connected, Convolution, Grouped Convolution, Depthwise Convolution
•Pooling, Normalization, Transformer
3.Review convolutional neural networks’ architecture
•AlexNet, VGG-16, ResNet-50, MobileNetV2
4.Introduce popular eﬃciency metrics for neural networks
•#Parameters, Model Size, Peak #Activations, MAC, FLOP, FLOPS, OP, OPS, Latency, Throughput
5.Lab 0: Tutorial on PyTorch and lab exercises
5

--- Slide 6 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neuron and Synapse
6
Synapse
Cell Body
Axon
Dendrite
Synaptic Terminals
Impulse
∑i wixi+bf
w0x0
w1x1
w2x2
yj=f(∑i wixi+b)
Activation
FunctionCell Body
Output Axon
Synapse
x2
x1
x0
Input Axon
Dendrite
w0

--- Slide 7 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Deep Neural Network
7
Neurons / Features / Activations
Synapses / Weights / Parameters
∑i wixi+bf
w0x0
w1x1
w2x2
yj=f(∑i wixi+b)
Activation
FunctionCell Body
Output Axon
Synapse
x2
x1
x0
Input Axon
Dendrite
w0
Layer 0
Layer 2
Layer 1
Inputs
Outputs
Hidden
Hidden
3-Layer Neural Network 
With 2 Hidden Layers
The dimensionality of these hidden layers 
determines the width of the model.

--- Slide 8 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Popular Neural Network Layers
8

--- Slide 9 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Fully-Connected Layer (Linear Layer)
The output neuron is connected to all input neurons.
•Shape of Tensors: 
•Input Features 
•Output Features 
•Weights 
•Bias 
X:(1,ci)
Y:(1,co)
W:(co,ci)
b:(co,)
9
y2y1y0
x4x3x2x1x0
w00 w42
yi=∑j wijxj+bi
ci
co
Notations
Input Channels
Output Channels
coci
=co
WTX Y
ci

--- Slide 10 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Fully-Connected Layer (Linear Layer)
The output neuron is connected to all input neurons.
•Shape of Tensors: 
•Input Features 
•Output Features 
•Weights 
•Bias 
X:(n,ci)
Y:(n,co)
W:(co,ci)
b:(co,)
10
n
ci
co
Notations
Batch Size
Input Channels
Output Channels
coci
=co
WTX Y
ci
n n
yi=∑j wijxj+bi
y2y1y0
x4x3x2x1x0
w00 w42

--- Slide 11 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Fully-Connected Layer (Linear Layer)
The output neuron is connected to all input neurons.
•Shape of Tensors: 
•Input Features 
•Output Features 
•Weights 
•Bias 
X:(n,ci)
Y:(n,co)
W:(co,ci)
b:(co,)
11
y2y1y0
x4x3x2x1x0
w00 w42
z1z0
Multilayer Perceptron (MLP)
coci
=co
WTX Y
ci
n n
n
ci
co
Notations
Batch Size
Input Channels
Output Channels

--- Slide 12 

## Source: `raw-material/slides/text/lec-03.txt`

--- Slide 1 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Image generated by SANA
EfficientML.ai Lecture 03: 
Pruning and Sparsity
Part I
Song Han
Associate Professor, MIT
Distinguished Scientist, NVIDIA
@SongHan_MIT

--- Slide 2 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Part 1 of This Course: Efficient Inference
2
Quantization
Pruning
Neural Architecture Search
Knowledge Distillation

--- Slide 3 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Memory is Expensive
Data Movement → More Memory Reference → More Energy
3
Computing's Energy Problem (and What We Can Do About it) [Horowitz, M., IEEE ISSCC 2014]
Operation Energy [pJ]
32 bit int ADD 0.1
32 bit ﬂoat ADD 0.9
32 bit Register File 1
32 bit int MULT 3.1
32 bit ﬂoat MULT 3.7
32 bit SRAM Cache 5
32 bit DRAM Memory 640
1 10 100 100010000
Rough Energy Cost For Various Operations in 45nm 0.9V
Relative Energy Cost
200 ✕
1 = 200
This image is in the public domain

--- Slide 4 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Memory is Expensive
Data Movement → More Memory Reference → More Energy
4
Computing's Energy Problem (and What We Can Do About it) [Horowitz, M., IEEE ISSCC 2014]
Operation Energy [pJ]
32 bit int ADD 0.1
32 bit ﬂoat ADD 0.9
32 bit Register File 1
32 bit int MULT 3.1
32 bit ﬂoat MULT 3.7
32 bit SRAM Cache 5
32 bit DRAM Memory 640
1 10 100 100010000
Rough Energy Cost For Various Operations in 45nm 0.9V
Relative Energy Cost
200 ✕
Battery images are in the public domain
Image 1, image 2, image 2, image 4
How should we make deep learning more eﬃcient?

--- Slide 5 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neural Network Pruning
•Introduction to Pruning 
•What is pruning?
•How should we formulate pruning?
•Determine the Pruning Granularity 
•In what pattern should we prune the neural 
network?
•Determine the Pruning Criterion 
•What synapses/neurons should we prune?
•Determine the Pruning Ratio 
•What should target sparsity be for each layer?
•Fine-tune/Train Pruned Neural Network 
•How should we improve performance of pruned 
models?
5
Learning Both Weights and Connections for Eﬃcient Neural Network [Han et al., NeurIPS 2015]
pruning
synapses
before pruning after pruning
pruning
neurons

--- Slide 6 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neural Network Pruning
•In general, we could formulate the pruning as 
follows:

subject to

• represents the objective function for neural 
network training;
• is input,  is original weights,  is pruned 
weights;
•  calculates the #nonzeros in , and  is 
the target #nonzeros.
argminWP L(x;WP)
∥Wp∥0<N
L
x W WP
∥Wp∥0 WP N
6
x x
argminW L(x;W) argminWP L(x;WP)
s.t.∥WP∥0≤N

--- Slide 7 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neural Network Pruning
•Introduction to Pruning 
•What is pruning?
•How should we formulate pruning?
•Determine the Pruning Granularity 
•In what pattern should we prune the neural 
network?
•Determine the Pruning Criterion 
•What synapses/neurons should we prune?
•Determine the Pruning Ratio 
•What should target sparsity be for each layer?
•Fine-tune/Train Pruned Neural Network 
•How should we improve performance of pruned 
models?
7
Learning Both Weights and Connections for Eﬃcient Neural Network [Han et al., NeurIPS 2015]
Pruning

--- Slide 8 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neural Network Pruning
•Introduction to Pruning 
•What is pruning?
•How should we formulate pruning?
•Determine the Pruning Granularity 
•In what pattern should we prune the neural 
network?
•Determine the Pruning Criterion 
•What synapses/neurons should we prune?
•Determine the Pruning Ratio 
•What should target sparsity be for each layer?
•Fine-tune/Train Pruned Neural Network 
•How should we improve performance of pruned 
models?
8
Learning Both Weights and Connections for Eﬃcient Neural Network [Han et al., NeurIPS 2015]
Pruning
which synapses?
?
?
which neurons?

--- Slide 9 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neural Network Pruning
•Introduction to Pruning 
•What is pruning?
•How should we formulate pruning?
•Determine the Pruning Granularity 
•In what pattern should we prune the neural 
network?
•Determine the Pruning Criterion 
•What synapses/neurons should we prune?
•Determine the Pruning Ratio 
•What should target sparsity be for each layer?
•Fine-tune/Train Pruned Neural Network 
•How sh

## Source: `raw-material/slides/text/lec-04.txt`

--- Slide 1 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Image generated by SANA
EfficientML.ai Lecture 04: 
Pruning and Sparsity
Part II
Song Han
Associate Professor, MIT
Distinguished Scientist, NVIDIA
@SongHan_MIT

--- Slide 2 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Neural Network Pruning
•Introduction to Pruning 
•What is pruning?
•How should we formulate pruning?
•Determine the Pruning Granularity 
•In what pattern should we prune the neural 
network?
•Determine the Pruning Criterion 
•What synapses/neurons should we prune?
•Determine the Pruning Ratio 
•What should target sparsity be for each layer?
•Fine-tune/Train Pruned Neural Network 
•How should we improve performance of pruned 
models?
2
Learning Both Weights and Connections for Eﬃcient Neural Network [Han et al., NeurIPS 2015]
pruning
synapses
before pruning after pruning
pruning
neurons

--- Slide 3 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Neural Network Pruning
Make neural network smaller by removing synapses and neurons
3
Souce: https://github.com/mit-han-lab/pruning-sparsity-publications
# Publications
0
800
1600
2400
3200
198919952001200720132019
#publications on pruning and sparse neural networks
Optimal
Brain Damage
Deep 
Compression
EIE
2:4 sparsity in A100 GPU 
2X peak performance, 1.5X measured BERT speedup

--- Slide 4 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Neural Network Pruning
•In general, we could formulate the pruning as 
follows:

subject to

• represents the objective function for neural 
network training;
• is input,  is original weights,  is pruned 
weights;
•  calculates the #nonzeros in , and  is 
the target #nonzeros.
argminWP L(x;WP)
∥Wp∥0<N
L
x W WP
∥Wp∥0 WP N
4
x x
argminW L(x;W) argminWP L(x;WP)
s.t.∥WP∥0≤N

--- Slide 5 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Pruning at Different Granularities
The case of convolutional layers
•Some of the commonly used pruning granularities
5
Exploring the granularity of sparsity in convolutional neural networks [Mao et al., CVPR-W]
ci=2
co=3
kw=3
kh=3
Preserved
Pruned
Fine-grained 
Pruning
Pattern-based 
Pruning
Vector-level 
Pruning
Kernel-level 
Pruning
Channel-level 
Pruning
Irregular Regular
like Tetris :)

--- Slide 6 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Selection of Synapses to Prune
•When removing parameters from a neural network model, 
•the less important the parameters being removed are, 
•the better the performance of pruned neural network is.
•Magnitude-based pruning considers weights with larger absolute values are more important 
than other weights. 
•For element-wise pruning,
Importance=|W|
6
•Example
3 -2
1 -5
Weight
|3||-2|
|1||-5|
Importance
L1-norm
Element-wise
3 0
0 -5
Pruned Weight
3 2
1 5

--- Slide 7 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Selection of Neurons to Prune
•When removing neurons from a neural network model, 
•the less useful the neurons being removed are, 
•the better the performance of pruned neural network is.
7
Neuron Pruning  
in Linear Layer
Channel Pruning  
in Convolution Layer
Weight Matrix
Recall: Neuron pruning is coarse-grained pruning indeed.

--- Slide 8 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Neural Network Pruning
•Introduction to Pruning 
•What is pruning?
•How should we formulate pruning?
•Determine the Pruning Granularity 
•In what pattern should we prune the neural 
network?
•Determine the Pruning Criterion 
•What synapses/neurons should we prune?
•Determine the Pruning Ratio 
•What should target sparsity be for each layer?
•Fine-tune/Train Pruned Neural Network 
•How should we improve performance of pruned 
models?
8
Learning Both Weights and Connections for Eﬃcient Neural Network [Han et al., NeurIPS 2015]
Pruning
prune 30%?
prune 50%?
prune 70%?

--- Slide 9 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Section 1: Pruning Ratio
9
How should we ﬁnd per-layer pruning ratios?

--- Slide 10 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Recap
Non-uniform pruning is better than uniform shrinking
10
AMC: Automl for Model Compression and Acceleration on Mobile Devices [He et al., ECCV 2018]
……
Channel PruneUniform Shrink
<
ImageNet Accuracy (%)
Latency (ms)
Uniform Scaling
Pruning (AMC)

--- Slide 11 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Recap

## Source: `raw-material/slides/text/lec-05.txt`

--- Slide 1 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Image generated by SANA
EfficientML.ai Lecture 05 
Quantization
Part I
Song Han
Associate Professor, MIT
Distinguished Scientist, NVIDIA
@SongHan_MIT

--- Slide 2 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Lecture Plan
Today we will:
1.Review the numeric data types, including integers 
and ﬂoating-point numbers (FP32, FP16, INT4, etc.)
2.Learn the basic concept of neural network 
quantization
3.Learn three types of common neural network 
quantization:
1.K-Means-based Quantization
2.Linear Quantization
3.Binary and Ternary Quantization
2
11001111
-2726252423222120= -49
× × × × × × × ×
+++++++
Continuous Signal Quantized Signal
time
Signal

--- Slide 3 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Low Bit Operations are Cheaper
Less Bit-Width → Less Energy
3
Computing's Energy Problem (and What We Can Do About it) [Horowitz, M., IEEE ISSCC 2014]
Operation Energy [pJ]
8 bit int ADD 0.03
32 bit int ADD 0.1
16 bit ﬂoat ADD 0.4
32 bit ﬂoat ADD 0.9
8 bit int MULT 0.2
32 bit int MULT 3.1
16 bit ﬂoat MULT 1.1
32 bit ﬂoat MULT 3.7
1 10 100 1000
Rough Energy Cost For Various Operations in 45nm 0.9V
30 ✕
16 ✕
1 = 200
This image is in the public domain

--- Slide 4 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Low Bit Operations are Cheaper
Less Bit-Width → Less Energy
4
Computing's Energy Problem (and What We Can Do About it) [Horowitz, M., IEEE ISSCC 2014]
Operation Energy [pJ]
8 bit int ADD 0.03
32 bit int ADD 0.1
16 bit ﬂoat ADD 0.4
32 bit ﬂoat ADD 0.9
8 bit int MULT 0.2
32 bit int MULT 3.1
16 bit ﬂoat MULT 1.1
32 bit ﬂoat MULT 3.7
1 10 100 1000
Rough Energy Cost For Various Operations in 45nm 0.9V
30 ✕
16 ✕
How should we make deep learning more eﬃcient?

--- Slide 5 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Numeric Data Types
5
How is numeric data represented in modern computing systems?

--- Slide 6 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Integer
•Unsigned Integer
•n-bit Range: 
•Signed Integer
•Sign-Magnitude Representation
•n-bit Range: 
•Both 000…00 and 100…00 represent 0
•Two’s Complement Representation
•n-bit Range: 
•000…00 represents 0
•100…00 represents 
[0,2n−1]
[−2n−1+1,2n−1−1]
[−2n−1,2n−1−1]
−2n−1
6
00110001
2726252423222120= 49
× × × × × × × ×
+++++++
10110001
-26252423222120= -49
× × × × × × ×
++++++
Sign Bit
11001111
-2726252423222120= -49
× × × × × × × ×
+++++++

--- Slide 7 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Fixed-Point Number
7
Integer Fraction.
+++++++
00110001
-232221202-12-22-32-4= 3.0625
× × × × × × × ×
(using 2’s complement representation)
+++++++
00110001
-2726252423222120) × 2-4 = 49 × 0.0625 = 3.0625
× × × × × × × ×
(
“Decimal” Point

--- Slide 8 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Floating-Point Number
Example: 32-bit ﬂoating-point number in IEEE 754 
8
Sign8 bit Exponent 23 bit Fraction
(-1)sign × (1 + Fraction) × 2Exponent-127 Exponent Bias = 127 = 28-1-1
(signiﬁcant / mantissa)
How to represent 0.265625?
0.265625 = 1.0625 × 2-2 = (1 + 0.0625) × 2125-127
00111110100010000000000000000000
125 0.0625
2-12-22-32-423222120

--- Slide 9 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Floating-Point Number
Example: 32-bit ﬂoating-point number in IEEE 754 
9
Sign8 bit Exponent 23 bit Fraction
(-1)sign × (1 + Fraction) × 2Exponent-127 Exponent Bias = 127 = 28-1-1
How should we represent 0?
(signiﬁcant / mantissa)

--- Slide 10 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Floating-Point Number
Example: 32-bit ﬂoating-point number in IEEE 754 
10
Sign8 bit Exponent 23 bit Fraction
(-1)sign × Fraction × 21-127
10000000000000000000000000000000
00000000000000000000000000000000
Subnormal Numbers, Exponent=0
(-1)sign × (1 + Fraction) × 2Exponent-127
0.265625 = 1.0625 × 2-2 = (1 + 0.0625) × 2125-127
00111110100010000000000000000000
125 0.0625
Normal Numbers, Exponent≠0
0 = 0 × 2-126
0 0
0 0
Normal number: (-1)sign × (1 + Fraction) × 20-127
Subnormal number:

--- Slide 11 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Floating-Point Number
Example: 32-bit ﬂoating-point number in IEEE 754 
11
Sign8 bit Exponent 23 bit Fraction
What is the smallest positive subnormal value?
(-1)sign × Fraction × 21-127(-1)sign × (1 + Fraction) × 2Exponent-127
Subnormal Numbers, Exponent=0Normal N

## Source: `raw-material/slides/text/lec-06.txt`

--- Slide 1 ---
MIT 6.5940: TinyML and Eﬃcient AI Computing https://eﬃcientml.ai
Image generated by SANA
EfficientML.ai Lecture 06 
Quantization
Part II
Song Han
Associate Professor, MIT
Distinguished Scientist, NVIDIA
@SongHan_MIT

--- Slide 2 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Lecture Plan
Today we will:
1.Review Linear Quantization.
2.Introduce Post-Training Quantization (PTQ) that quantizes a ﬂoating-point neural network 
model, including: channel quantization, group quantization, and range clipping.
3.Introduce Quantization-Aware Training (QAT) that emulates inference-time quantization during 
the training/ﬁne-tuning and recover the accuracy.
4.Introduce binary and ternary quantization.
5.Introduce automatic mixed-precision quantization.
2

--- Slide 3 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Neural Network Quantization
3
K-Means-based 
Quantization
Linear 
Quantization
Storage Floating-Point Weights Integer Weights;
Floating-Point 
Codebook
Integer Weights
Computation Floating-Point Arithmetic Floating-Point Arithmetic Integer Arithmetic
2.09-0.981.480.09
0.05-0.14-1.082.12
-0.911.92 0-1.03
1.87 0 1.531.49
3 0 2 1
1 1 0 3
0 3 1 0
3 1 2 2
2.00
1.50
0.00
-1.00
3:
2:
1:
0:
1 -2 0 -1
-1-1-2 1
-2 1 -1-2
1 -1 0 0
1.07-1( )

--- Slide 4 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
K-Means-based Weight Quantization
4
Deep Compression [Han et al., ICLR 2016]
2.09-0.981.480.09
0.05-0.14-1.082.12
-0.911.92 0 -1.03
1.87 0 1.531.49
 weights
(32-bit ﬂoat)
3 0 2 1
1 1 0 3
0 3 1 0
3 1 2 2
 cluster index
(2-bit int)
2.00
1.50
0.00
-1.00
3:
2:
1:
0:
centroids
cluster
1.96
1.48
-0.04
-0.97
ﬁne-tuned
centroids

--- Slide 5 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
K-Means-based Weight Quantization
Accuracy vs. compression rate for AlexNet on ImageNet dataset
5
Deep Compression [Han et al., ICLR 2016]
Accuracy Loss
-4.5%
-4.0%
-3.5%
-3.0%
-2.5%
-2.0%
-1.5%
-1.0%
-0.5%
0.0%
0.5%
Model Size Ratio after Compression 
2% 5% 8% 11% 14% 17% 20%
Pruning + Quantization 
 Pruning Only
 Quantization Only

--- Slide 6 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Linear Quantization
6
BinaryDecimal
01 1
00 0
11 -1
10 -2
2.14-1.071.07 0
0 0 -1.072.14
-1.072.14 0 -1.07
2.14 0 1.071.07
 weights
(32-bit ﬂoat)
 quantized weights
(2-bit signed int)
scale
(32-bit ﬂoat)
zero point
(2-bit signed int)
2.09-0.981.480.09
0.05-0.14-1.082.12
-0.911.92 0 -1.03
1.87 0 1.531.49
1 -2 0 -1
-1 -1 -2 1
-2 1 -1 -2
1 -1 0 0
1.07-1( ) =
An aﬃne mapping of integers to real numbers r=S(q−Z)

--- Slide 7 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Linear Quantization
An aﬃne mapping of integers to real numbers r=S(q−Z)
7
Quantization and Training of Neural Networks for Eﬃcient Integer-Arithmetic-Only Inference  [Jacob et al., CVPR 2018]
r
rmin
q
rmax
Z
0
×S
qmin qmax
Floating-point
Integer
Floating-point Scale
Zero point
Floating-point range
Bit Widthqmin qmax
2 -2 1
3 -4 3
4 -8 7
N -2N-1 2N-1-1

--- Slide 8 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Linear Quantized Fully-Connected Layer
Linear Quantization is an aﬃne mapping of integers to real numbers r=S(q−Z)
•Consider the following fully-connected layer.
8
Y=WX+b
ZW=0
Zb=0,Sb=SWSX
qY=SWSX SY (qWqX+qbias)+ZY
qbias=qb−ZXqW
N-bit Int Mult. 
32-bit Int Add.
Rescale to 
N-bit Int
N-bit Int 
Add
Note: both  and  are 32 bits.qb qbias

--- Slide 9 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Linear Quantized Convolution Layer
Linear Quantization is an aﬃne mapping of integers to real numbers r=S(q−Z)
•Consider the following convolution layer.
9
Y=Conv(W,X)+b
ZW=0
Zb=0,Sb=SWSX
qY=SWSX SY (Conv(qW,qX)+qbias)+ZY
qbias=qb−Conv(qW,ZX)
N-bit Int Mult. 
32-bit Int Add.
Rescale to 
N-bit Int
N-bit Int 
Add
Note: both  and  are 32 bits.qb qbias

--- Slide 10 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Post-Training Quantization
10
How should we get the optimal linear quantization parameters (S, Z)?
Topic I: Quantization Granularity 
Topic II: Dynamic Range Clipping 
Topic III: Rounding

--- Slide 11 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Post-Training Quantization
11
Topic I: Quantization Granularity 
Topic II: Dynamic Range Clipping 
Topic III: Rounding

--- Slide 12 ---
https://eﬃcientml.aiMIT 6.5940: TinyML and Eﬃcient AI Computing
Quantization Granularity
•Per-Tensor Quantizat
