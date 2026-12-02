# HAQ: Hardware-Aware Automated Quantization with Mixed Precision

- **Year / Venue:** 2019 · CVPR · MIT 6.5940 Lec 6
- **Theme:** `model_compression_and_precision` · **Fundamental Limit:** `information`
- **Hardware Target:** Edge & Cloud Accelerators
- **Linked MML Packet:** [`mml/quantization-granularity-and-qat.json`](../../mml/quantization-granularity-and-qat.json)
- **Linked Zero-GPU Lab:** `labs/lab03_quantization_granularity_and_qat.py`
- **Feeds North-Star Product(s):** [`02-precision-outlier-compiler`](../../vision/products/02-precision-outlier-compiler.md), [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Uses hardware simulator latency/energy feedback to assign different bit-widths per layer rather than uniform INT8/INT4.

## Verified / Structural Leverage

Matches uniform higher-bit accuracy while cutting latency and energy on memory-bound layers.

## Honest Failure Mode & Boundary

Mixed-precision kernels increase compiler complexity when hardware lacks native sub-byte unpacking.
