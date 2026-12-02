# NAAS: Neural Accelerator Architecture Search

- **Year / Venue:** 2021 · DAC · MIT 6.5940 Lec 8
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml` · **Fundamental Limit:** `boundary_constraint`
- **Hardware Target:** Custom Systolic Array / Edge ASICs
- **Linked MML Packet:** [`mml/hardware-aware-nas-and-tinyml-sram.json`](../../mml/hardware-aware-nas-and-tinyml-sram.json)
- **Linked Zero-GPU Lab:** `labs/lab04_hardware_aware_nas_and_tinyml_sram.py`
- **Feeds North-Star Product(s):** [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Jointly searches neural network layer shapes alongside hardware PE array dimensions, buffer sizes, and dataflow mapping.

## Verified / Structural Leverage

Eliminates idle systolic-array lanes caused by mismatched channel counts and buffer boundaries.

## Honest Failure Mode & Boundary

Only applies when hardware architecture is still co-designable (ASIC/FPGA), not fixed off-the-shelf silicon.
