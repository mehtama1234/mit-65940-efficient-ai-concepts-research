"""Tests for External Gate 1 GPU calibration probe and receipt validator CLI."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace


SCRIPT_PATH = Path(__file__).resolve().parents[2] / "deploy" / "run_gpu_calibration_gate.py"


def _load_gate_module():
    spec = importlib.util.spec_from_file_location("run_gpu_calibration_gate", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_missing_nvidia_smi_returns_hold_with_claims_disallowed(monkeypatch, capsys) -> None:
    gate = _load_gate_module()

    def _raise_missing(*args, **kwargs):
        raise FileNotFoundError("nvidia-smi not found")

    monkeypatch.setattr(gate.subprocess, "run", _raise_missing)

    report = gate.detect_nvidia_gpus()
    assert report == {
        "gate": "external_gpu_hardware",
        "status": "HOLD",
        "reason": "no_gpu_detected",
        "claims_allowed": False,
    }

    exit_hold = gate.main([])
    assert exit_hold == 2
    out_hold = json.loads(capsys.readouterr().out)
    assert out_hold["status"] == "HOLD"
    assert out_hold["claims_allowed"] is False

    exit_check_only = gate.main(["--check-only"])
    assert exit_check_only == 0
    out_check_only = json.loads(capsys.readouterr().out)
    assert out_check_only["status"] == "HOLD"
    assert out_check_only["claims_allowed"] is False


def test_nonzero_nvidia_smi_returns_hold_with_claims_disallowed() -> None:
    gate = _load_gate_module()

    def _failing_smi(*args, **kwargs):
        return SimpleNamespace(returncode=9, stdout="", stderr="NVIDIA-SMI has failed")

    report = gate.detect_nvidia_gpus(runner=_failing_smi)
    assert report["gate"] == "external_gpu_hardware"
    assert report["status"] == "HOLD"
    assert report["reason"] == "no_gpu_detected"
    assert report["claims_allowed"] is False


def test_valid_receipt_computes_sha256_and_preserves_claims_false(tmp_path: Path) -> None:
    receipt_payload = {
        "hardware_id": "h100_sxm_80gb",
        "measured": {
            "b_eff_tb_s": 3.0,
            "i_ridge_flops_per_byte": 295.0,
        },
        "sample_count": 3,
        "claims_allowed": False,
    }
    receipt_file = tmp_path / "valid_receipt.json"
    raw_text = json.dumps(receipt_payload, indent=2)
    receipt_file.write_text(raw_text, encoding="utf-8")
    expected_sha256 = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()

    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--validate-receipt", str(receipt_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report["gate"] == "external_gpu_hardware"
    assert report["status"] == "VALIDATED"
    assert report["hardware_id"] == "h100_sxm_80gb"
    assert report["sample_count"] == 3
    assert len(report["receipt_sha256"]) == 64
    assert report["receipt_sha256"] == expected_sha256
    assert report["claims_allowed"] is False


def test_receipt_with_claims_allowed_true_is_rejected(tmp_path: Path) -> None:
    receipt_payload = {
        "hardware_id": "h100_sxm_80gb",
        "measured": {"b_eff_tb_s": 3.0},
        "sample_count": 5,
        "claims_allowed": True,
    }
    receipt_file = tmp_path / "promoted_receipt.json"
    receipt_file.write_text(json.dumps(receipt_payload), encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--validate-receipt", str(receipt_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    report = json.loads(proc.stdout)
    assert report["status"] == "REJECTED"
    assert report["reason"] == "claims_allowed_must_be_false"
    assert report["claims_allowed"] is False
    assert len(report["receipt_sha256"]) == 64


def test_receipt_missing_required_fields_is_rejected(tmp_path: Path) -> None:
    receipt_file = tmp_path / "incomplete_receipt.json"
    receipt_file.write_text(json.dumps({"hardware_id": "h100_sxm_80gb"}), encoding="utf-8")

    gate = _load_gate_module()
    report, exit_code = gate.validate_receipt(receipt_file)
    assert exit_code == 1
    assert report["status"] == "REJECTED"
    assert report["claims_allowed"] is False
    assert any("measured" in err for err in report["errors"])
    assert any("sample_count" in err for err in report["errors"])
