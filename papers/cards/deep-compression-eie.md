# Deep Compression & EIE (Efficient Inference Engine)

- **Year / Venue:** 2016 · ICLR / ISCA · MIT 6.5940 Lec 3-5
- **Theme:** `model_compression_and_precision` · **Fundamental Limit:** `waiting_or_movement`
- **Hardware Target:** Custom sparse ASIC (CSC weight storage)
- **Linked MML Packet:** [`mml/pruning-and-hardware-sparsity.json`](../../mml/pruning-and-hardware-sparsity.json)
- **Linked Zero-GPU Lab:** `labs/lab02_pruning_and_hardware_sparsity.py`
- **Feeds North-Star Product(s):** [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md), [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Combines iterative magnitude pruning, k-means weight sharing, Huffman coding, and custom CSC zero-skipping processing elements.

## Verified / Structural Leverage

Demonstrated 10×+ static weight compression and direct sparse acceleration in custom silicon.

## Honest Failure Mode & Boundary

Irregular CSC pointer chasing slows down commodity dense GPUs (0.91× at 50% CSR in Lab 02).
