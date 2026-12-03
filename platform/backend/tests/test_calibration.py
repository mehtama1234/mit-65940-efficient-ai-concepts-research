from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.calibration import calibrate_source


def _jsonl(rows: list[dict]) -> str:
    return "\n".join(json.dumps(row, separators=(",", ":")) for row in rows)


def _rows() -> list[dict]:
    rows = []
    for i, slope in enumerate((2.0, 3.0, 4.0), start=1):
        rows.append({"sample_id": f"s{i}", "timestamp": f"2026-11-30T00:00:0{i}Z",
                     "arithmetic_intensity_flops_per_byte": 10.0,
                     "achieved_tflops": 10.0 * slope, "regime": "memory_bound",
                     "kv_migration_latency_ms": float(i), "observed_tpot_ms": 50.0,
                     "compiled_slo_tpot_ms": 40.0, "speculation_acceptance": 0.5,
                     "compiled_min_speculation_acceptance": 0.6})
    return rows


def test_jsonl_calibration_hash_fit_and_drift_flags() -> None:
    source = _jsonl(_rows())
    result = calibrate_source(text=source, source_format="jsonl", hardware_id="h100_sxm_80gb")
    assert result["telemetry_mode"] == "operator_supplied_telemetry"
    assert result["source_verification"] == "submitted_bytes_hash_pinned_origin_unverified"
    assert result["claims_allowed"] is False
    assert result["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert result["measured"]["b_eff_tb_s"] == 3.0
    assert result["measured"]["i_ridge_flops_per_byte"] > 0
    assert result["measured"]["kv_migration_latency_ms"]["available"] is True
    assert {flag["metric"] for flag in result["drift_flags"]} == {"tpot_ms", "speculation_acceptance"}
    assert result["acceptance_passed"] is False


def test_incomplete_telemetry_cannot_produce_fit() -> None:
    rows = _rows()[:2]
    with pytest.raises(ValueError, match="at least three"):
        calibrate_source(text=_jsonl(rows), source_format="jsonl", hardware_id="h100_sxm_80gb")
    rows = _rows()
    rows[0].pop("achieved_tflops")
    with pytest.raises(ValueError, match="achieved_tflops"):
        calibrate_source(text=_jsonl(rows), source_format="jsonl", hardware_id="h100_sxm_80gb")
    rows = _rows()
    for row in rows:
        row.pop("observed_tpot_ms")
        row.pop("compiled_slo_tpot_ms")
        row.pop("speculation_acceptance")
        row.pop("compiled_min_speculation_acceptance")
    result = calibrate_source(text=_jsonl(rows), source_format="jsonl", hardware_id="h100_sxm_80gb")
    assert result["drift_threshold_count"] == 0
    assert result["drift_flags"] == []
    assert result["measured"]["kv_migration_latency_ms"]["sample_count"] == 3


def test_prometheus_calibration_and_api_ledger_readback() -> None:
    lines = []
    for i, slope in enumerate((2.0, 3.0, 4.0), start=1):
        labels = f'sample_id="p{i}",timestamp="2026-11-30T00:00:0{i}Z"'
        lines.extend([
            f'roofline_calibration_arithmetic_intensity_flops_per_byte{{{labels}}} 10',
            f'roofline_calibration_achieved_tflops{{{labels}}} {10*slope}',
            f'roofline_calibration_regime{{sample_id="p{i}",timestamp="2026-11-30T00:00:0{i}Z",regime="memory_bound"}} 1',
        ])
    source = "\n".join(lines) + "\n"
    result = calibrate_source(text=source, source_format="prometheus", hardware_id="h100_sxm_80gb")
    assert result["sample_count"] == 3
    assert result["measured"]["b_eff_tb_s"] == 3.0

    client = TestClient(app)
    response = client.post("/api/v1/ledger/calibrate", json={
        "format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "synthetic contract fixture",
        "source_ref": "tests/test_calibration.py", "source_text": _jsonl(_rows()),
    })
    assert response.status_code == 200, response.text
    receipt = response.json()
    assert receipt["claims_allowed"] is False
    assert receipt["source_sha256"] == hashlib.sha256(_jsonl(_rows()).encode()).hexdigest()
    ledger = client.get("/api/v1/ledger/runs?module=telemetry_calibration").json()
    assert any(run["id"] == receipt["run_id"] for run in ledger["runs"])
    assert any(run["summary"]["source_sha256"] == receipt["source_sha256"] for run in ledger["runs"])


def test_calibration_rejects_unknown_hardware_and_oversize_source() -> None:
    with pytest.raises(ValueError, match="unknown hardware"):
        calibrate_source(text="", source_format="jsonl", hardware_id="unknown")
    with pytest.raises(ValueError, match="exceeds"):
        calibrate_source(text="x" * (256 * 1024 + 1), source_format="jsonl", hardware_id="h100_sxm_80gb")


def test_rejected_calibration_attempt_is_hash_pinned_in_ledger() -> None:
    source = _jsonl(_rows()[:2])
    client = TestClient(app)
    response = client.post("/api/v1/ledger/calibrate", json={
        "format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "incomplete fixture",
        "source_ref": "tests/test_calibration.py", "source_text": source,
    })
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    ledger = client.get("/api/v1/ledger/runs?module=telemetry_calibration_rejected").json()
    rejected = next(run for run in ledger["runs"] if run["id"] == detail["run_id"])
    assert rejected["summary"]["rejected"] is True
    assert rejected["summary"]["claims_allowed"] is False
