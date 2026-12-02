# MCUNet & MCUNetV2: TinyNAS and Patch-Based Inference on 256 KB Microcontrollers

- **Year / Venue:** 2020-2021 · NeurIPS · MIT 6.5940 Lec 10
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml` · **Fundamental Limit:** `boundary_constraint`
- **Hardware Target:** IoT Microcontrollers (256 KB SRAM, 1 MB Flash)
- **Linked MML Packet:** [`mml/hardware-aware-nas-and-tinyml-sram.json`](../../mml/hardware-aware-nas-and-tinyml-sram.json)
- **Linked Zero-GPU Lab:** `labs/lab04_hardware_aware_nas_and_tinyml_sram.py`
- **Feeds North-Star Product(s):** [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Co-designs SRAM-bounded TinyNAS with patch-based spatial slicing across early high-resolution layers plus receptive-field redistribution.

## Verified / Structural Leverage

Cuts early peak activation SRAM 12.2× (1568 KB → 128 KB, fitting 256 KB MCU in Lab 04).

## Honest Failure Mode & Boundary

Adds slight border-overlap recomputation unless receptive fields are redistributed.
