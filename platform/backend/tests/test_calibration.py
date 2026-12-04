from __future__ import annotations

import csv
import hashlib
import io
import json
from uuid import uuid4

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


def test_prometheus_calibration_and_api_ledger_readback(signed_auth) -> None:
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
    }, headers=signed_auth())
    assert response.status_code == 200, response.text
    receipt = response.json()
    assert receipt["claims_allowed"] is False
    assert receipt["source_sha256"] == hashlib.sha256(_jsonl(_rows()).encode()).hexdigest()
    ledger = client.get("/api/v1/ledger/runs?module=telemetry_calibration", headers=signed_auth()).json()
    assert any(run["id"] == receipt["run_id"] for run in ledger["runs"])
    assert any(run["summary"]["source_sha256"] == receipt["source_sha256"] for run in ledger["runs"])


def test_calibration_rejects_unknown_hardware_and_oversize_source() -> None:
    with pytest.raises(ValueError, match="unknown hardware"):
        calibrate_source(text="", source_format="jsonl", hardware_id="unknown")
    with pytest.raises(ValueError, match="exceeds"):
        calibrate_source(text="x" * (256 * 1024 + 1), source_format="jsonl", hardware_id="h100_sxm_80gb")


def test_rejected_calibration_attempt_is_hash_pinned_in_ledger(signed_auth) -> None:
    source = _jsonl(_rows()[:2])
    client = TestClient(app)
    response = client.post("/api/v1/ledger/calibrate", json={
        "format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "incomplete fixture",
        "source_ref": "tests/test_calibration.py", "source_text": source,
    }, headers=signed_auth())
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    ledger = client.get("/api/v1/ledger/runs?module=telemetry_calibration_rejected", headers=signed_auth()).json()
    rejected = next(run for run in ledger["runs"] if run["id"] == detail["run_id"])
    assert rejected["summary"]["rejected"] is True
    assert rejected["summary"]["claims_allowed"] is False


def test_calibration_ledger_and_metrics_are_tenant_scoped(signed_auth):
    source = _jsonl(_rows())
    payload = {
        "format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "tenant fixture",
        "source_ref": "tests/test_calibration.py", "source_text": source,
    }
    client = TestClient(app)
    unique = uuid4().hex
    tenant_a_id = f"tenant:a:{unique}"
    tenant_b_id = f"tenant:b:{unique}"
    tenant_a = signed_auth(tenant=tenant_a_id, subject="user:a")
    tenant_b = signed_auth(tenant=tenant_b_id, subject="user:b")
    run_a = client.post("/api/v1/ledger/calibrate", json=payload, headers=tenant_a)
    payload_b = {**payload, "hardware_id": "b200_192gb"}
    run_b = client.post("/api/v1/ledger/calibrate", json=payload_b, headers=tenant_b)
    assert run_a.status_code == run_b.status_code == 200

    public = client.get("/api/v1/ledger/runs?module=telemetry_calibration")
    assert public.status_code == 200 and public.json()["runs"] == []
    rows_a = client.get("/api/v1/ledger/runs?module=telemetry_calibration", headers=tenant_a).json()["runs"]
    rows_b = client.get("/api/v1/ledger/runs?module=telemetry_calibration", headers=tenant_b).json()["runs"]
    assert [row["id"] for row in rows_a] == [run_a.json()["run_id"]]
    assert [row["id"] for row in rows_b] == [run_b.json()["run_id"]]
    assert rows_a[0]["owner_tenant_id"] == tenant_a_id
    assert rows_a[0]["created_by_subject"] == "user:a"
    csv_a = client.get("/api/v1/ledger/export.csv?module=telemetry_calibration", headers=tenant_a)
    assert csv_a.status_code == 200
    csv_ids = {row["id"] for row in csv.DictReader(io.StringIO(csv_a.text))}
    assert str(run_a.json()["run_id"]) in csv_ids
    assert str(run_b.json()["run_id"]) not in csv_ids
    cross_tenant = client.get(
        f"/api/v1/ledger/diff?run_a={run_a.json()['run_id']}&run_b={run_b.json()['run_id']}",
        headers=tenant_a,
    )
    assert cross_tenant.status_code == 404
    metrics_a = client.get("/metrics", headers=tenant_a)
    metrics_b = client.get("/metrics", headers=tenant_b)
    assert metrics_a.status_code == metrics_b.status_code == 200
    assert 'hardware_id="h100_sxm_80gb"' in metrics_a.text
    assert 'hardware_id="b200_192gb"' not in metrics_a.text
    assert 'hardware_id="b200_192gb"' in metrics_b.text
    assert 'hardware_id="h100_sxm_80gb"' not in metrics_b.text


def test_calibration_requires_operator_scope_and_signed_identity(signed_auth):
    client = TestClient(app)
    payload = {"format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "fixture",
               "source_ref": "tests/test_calibration.py", "source_text": _jsonl(_rows())}
    assert client.post("/api/v1/ledger/calibrate", json=payload).status_code == 401
    assert client.post("/api/v1/ledger/calibrate", json=payload, headers=signed_auth(scopes=["ledger:read"])).status_code == 403
    assert client.get("/metrics").status_code == 401


def test_local_observability_fixture_is_explicit_and_local_only(monkeypatch):
    from app.db import init_db

    init_db()
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "local")
    monkeypatch.setenv("PLATFORM_AUTH_LOCAL_FIXTURE", "true")
    client = TestClient(app)
    payload = {"format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "local fixture",
               "source_ref": "tests/test_calibration.py", "source_text": _jsonl(_rows())}
    imported = client.post("/api/v1/ledger/calibrate", json=payload)
    assert imported.status_code == 200, imported.text
    assert client.get("/metrics").status_code == 200

    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    denied = client.post("/api/v1/ledger/calibrate", json=payload)
    assert denied.status_code == 503
