#!/usr/bin/env python3
"""Turnkey Operator CLI for External Gate 1 (Target GPU / Edge Silicon Calibration).

Honesty invariant:
- Never fabricates GPU hardware or telemetry.
- Never promotes `claims_allowed` to `true`; human/governed promotion is required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

GATE_NAME = "external_gpu_hardware"
NVIDIA_SMI_CMD = [
    "nvidia-smi",
    "--query-gpu=name,memory.total,driver_version",
    "--format=csv,noheader",
]
REQUIRED_RECEIPT_FIELDS = ("hardware_id", "measured", "sample_count")


def _parse_nvidia_smi_csv(stdout: str) -> list[dict[str, str]]:
    gpus: list[dict[str, str]] = []
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) >= 3 and parts[0]:
            gpus.append(
                {
                    "name": parts[0],
                    "memory_total": parts[1],
                    "driver_version": parts[2],
                }
            )
    return gpus


def detect_nvidia_gpus(
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    """Probe for real NVIDIA GPUs via nvidia-smi without fabricating telemetry."""
    try:
        proc = runner(
            NVIDIA_SMI_CMD,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        return {
            "gate": GATE_NAME,
            "status": "HOLD",
            "reason": "no_gpu_detected",
            "claims_allowed": False,
        }

    if getattr(proc, "returncode", 1) != 0:
        return {
            "gate": GATE_NAME,
            "status": "HOLD",
            "reason": "no_gpu_detected",
            "claims_allowed": False,
        }

    gpus = _parse_nvidia_smi_csv(getattr(proc, "stdout", "") or "")
    if not gpus:
        return {
            "gate": GATE_NAME,
            "status": "HOLD",
            "reason": "no_gpu_detected",
            "claims_allowed": False,
        }

    return {
        "gate": GATE_NAME,
        "status": "READY_FOR_CALIBRATION",
        "reason": "nvidia_gpu_detected",
        "gpu_count": len(gpus),
        "gpus": gpus,
        "claims_allowed": False,
    }


def validate_receipt(receipt_path: str | Path) -> tuple[dict[str, Any], int]:
    """Validate an operator-supplied hardware calibration JSON receipt.

    Checks required fields (`hardware_id`, `measured`, `sample_count`),
    computes the 64-char SHA-256 digest of the receipt bytes, and enforces
    that `claims_allowed` remains `False` until explicitly promoted.
    """
    path = Path(receipt_path)
    if not path.is_file():
        return (
            {
                "gate": GATE_NAME,
                "status": "REJECTED",
                "reason": "receipt_file_not_found",
                "errors": [f"Receipt file not found: {path}"],
                "receipt_path": str(path),
                "claims_allowed": False,
            },
            1,
        )

    raw_bytes = path.read_bytes()
    digest = hashlib.sha256(raw_bytes).hexdigest()

    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return (
            {
                "gate": GATE_NAME,
                "status": "REJECTED",
                "reason": "invalid_json",
                "errors": [f"Invalid JSON receipt: {exc}"],
                "receipt_path": str(path),
                "receipt_sha256": digest,
                "claims_allowed": False,
            },
            1,
        )

    if not isinstance(payload, dict):
        return (
            {
                "gate": GATE_NAME,
                "status": "REJECTED",
                "reason": "receipt_must_be_object",
                "errors": ["Receipt JSON root must be an object."],
                "receipt_path": str(path),
                "receipt_sha256": digest,
                "claims_allowed": False,
            },
            1,
        )

    errors: list[str] = []

    for field in REQUIRED_RECEIPT_FIELDS:
        if field not in payload:
            errors.append(f"Missing required field: {field}")

    hardware_id = payload.get("hardware_id")
    if "hardware_id" in payload and (not isinstance(hardware_id, str) or not hardware_id.strip()):
        errors.append("Field 'hardware_id' must be a non-empty string.")

    measured = payload.get("measured")
    if "measured" in payload and (not isinstance(measured, dict) or len(measured) == 0):
        errors.append("Field 'measured' must be a non-empty object.")

    sample_count = payload.get("sample_count")
    if "sample_count" in payload and (
        isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 1
    ):
        errors.append("Field 'sample_count' must be a positive integer.")

    if "claims_allowed" in payload and payload["claims_allowed"] is not False:
        errors.append("Field 'claims_allowed' must be false until governed promotion.")

    if errors:
        reason = (
            "claims_allowed_must_be_false"
            if len(errors) == 1 and "claims_allowed" in errors[0]
            else "receipt_validation_failed"
        )
        return (
            {
                "gate": GATE_NAME,
                "status": "REJECTED",
                "reason": reason,
                "errors": errors,
                "receipt_path": str(path),
                "receipt_sha256": digest,
                "claims_allowed": False,
            },
            1,
        )

    return (
        {
            "gate": GATE_NAME,
            "status": "VALIDATED",
            "reason": "receipt_validated_awaiting_promotion",
            "receipt_path": str(path),
            "receipt_sha256": digest,
            "hardware_id": hardware_id,
            "sample_count": sample_count,
            "claims_allowed": False,
        },
        0,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="External Gate 1 (Target GPU / Edge Silicon) calibration probe and receipt validator."
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Exit 0 instead of 2 when no GPU is detected (HOLD).",
    )
    parser.add_argument(
        "--validate-receipt",
        metavar="PATH",
        help="Validate an operator-supplied hardware calibration JSON receipt.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.validate_receipt:
        report, exit_code = validate_receipt(args.validate_receipt)
        print(json.dumps(report, indent=2))
        return exit_code

    report = detect_nvidia_gpus()
    print(json.dumps(report, indent=2))
    if report["status"] == "HOLD":
        return 0 if args.check_only else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
