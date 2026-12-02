# Knowledge Distillation (Hinton et al.) & NetAug: Augmenting Tiny Models

- **Year / Venue:** 2015 / 2022 · NeurIPS / ECCV · MIT 6.5940 Lec 9
- **Theme:** `model_compression_and_precision` · **Fundamental Limit:** `sample_support`
- **Hardware Target:** Tiny Edge & Compact Student Models
- **Linked MML Packet:** [`mml/knowledge-distillation-and-netaug.json`](../../mml/knowledge-distillation-and-netaug.json)
- **Linked Zero-GPU Lab:** `labs/lab09_knowledge_distillation_and_netaug.py`
- **Feeds North-Star Product(s):** [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md), [`05-cluster-and-peft-autopilot`](../../vision/products/05-cluster-and-peft-autopilot.md)

## Core Mechanism

Transfers temperature-scaled soft teacher logits (T^2 KL) and puts underfitting tiny models inside wider NetAug training paths dropped at deployment.

## Verified / Structural Leverage

T=4 lifts target entropy 0.504 → 1.798 bits (44.07% near-miss cousin signal); NetAug adds 0.0% test FLOPs (Lab 09).

## Honest Failure Mode & Boundary

Weak teachers or huge teacher-student capacity gaps degrade transfer.
