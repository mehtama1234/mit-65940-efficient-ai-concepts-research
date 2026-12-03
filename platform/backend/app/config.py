"""Hardware catalog and paths for RooflineOS."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parents[1]
DB_PATH = Path(os.environ.get("ROOFLINE_DB_PATH", BACKEND_ROOT / "rooflineos.db")).expanduser().resolve()

HARDWARE_CATALOG: dict[str, dict[str, Any]] = {
    "h100_sxm_80gb": {
        "id": "h100_sxm_80gb",
        "name": "NVIDIA H100 SXM (80 GB)",
        "peak_fp16_tflops": 989.0,
        "hbm_bw_tb_s": 3.35,
        "hbm_gb": 80.0,
        "hourly_usd": 3.20,
        "b_spec_off": 24,
        "nvlink_gbps": 900.0,
    },
    "b200_192gb": {
        "id": "b200_192gb",
        "name": "NVIDIA B200 (192 GB)",
        "peak_fp16_tflops": 2250.0,
        "hbm_bw_tb_s": 8.0,
        "hbm_gb": 192.0,
        "hourly_usd": 5.50,
        "b_spec_off": 28,
        "nvlink_gbps": 1800.0,
    },
    "rtx_5090_32gb": {
        "id": "rtx_5090_32gb",
        "name": "NVIDIA RTX 5090 (32 GB)",
        "peak_fp16_tflops": 419.0,
        "hbm_bw_tb_s": 1.79,
        "hbm_gb": 32.0,
        "hourly_usd": 0.90,
        "b_spec_off": 16,
        "nvlink_gbps": 64.0,
    },
    "apple_m4_max_128gb": {
        "id": "apple_m4_max_128gb",
        "name": "Apple M4 Max Unified (128 GB)",
        "peak_fp16_tflops": 54.0,
        "hbm_bw_tb_s": 0.546,
        "hbm_gb": 128.0,
        "hourly_usd": 0.40,
        "b_spec_off": 8,
        "nvlink_gbps": 0.0,
    },
    "jetson_thor_128gb": {
        "id": "jetson_thor_128gb",
        "name": "NVIDIA Jetson Thor (128 GB)",
        "peak_fp16_tflops": 250.0,
        "hbm_bw_tb_s": 0.273,
        "hbm_gb": 128.0,
        "hourly_usd": 0.35,
        "b_spec_off": 12,
        "nvlink_gbps": 0.0,
    },
    "cortex_m7_256kb": {
        "id": "cortex_m7_256kb",
        "name": "ARM Cortex-M7 MCU (256 KB SRAM / 1 MB Flash)",
        "peak_fp16_tflops": 0.0005,
        "hbm_bw_tb_s": 0.002,
        "hbm_gb": 0.00025,
        "hourly_usd": 0.001,
        "b_spec_off": 1,
        "nvlink_gbps": 0.0,
    },
}


def get_hardware(hardware_id: str) -> dict[str, Any]:
    return HARDWARE_CATALOG.get(hardware_id, HARDWARE_CATALOG["h100_sxm_80gb"])
