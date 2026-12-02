# Once-for-All (OFA): Train One Network and Specialize It for Efficient Deployment

- **Year / Venue:** 2020 · ICLR · MIT 6.5940 Lec 8
- **Theme:** `hardware_aware_search_and_extreme_edge_tinyml` · **Fundamental Limit:** `sample_support`
- **Hardware Target:** Diverse Fleet (MCU, Mobile, Edge GPU, Cloud)
- **Linked MML Packet:** [`mml/hardware-aware-nas-and-tinyml-sram.json`](../../mml/hardware-aware-nas-and-tinyml-sram.json)
- **Linked Zero-GPU Lab:** `labs/lab04_hardware_aware_nas_and_tinyml_sram.py`
- **Feeds North-Star Product(s):** [`03-edge-robotics-tinyforge`](../../vision/products/03-edge-robotics-tinyforge.md)

## Core Mechanism

Trains one weight-sharing supernet via progressive shrinking (kernel → depth → width) so device specialization becomes a fast predictor-guided slice.

## Verified / Structural Leverage

16.67× training cost reduction across 20 hardware targets vs independent NAS runs (Lab 04).

## Honest Failure Mode & Boundary

Overkill if deploying to only one fixed chip forever; progressive shrinking schedule requires careful tuning to avoid subnet interference.
