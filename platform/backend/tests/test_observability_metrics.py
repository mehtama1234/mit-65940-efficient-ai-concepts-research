from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.db import init_db, latest_runs_by_hardware, log_simulation_run


def test_sqlite_volume_path_creates_nested_directory(tmp_path) -> None:
    db_path = tmp_path / "persistent" / "rooflineos.db"
    init_db(db_path)
    assert db_path.is_file()


def test_latest_calibration_lookup_is_not_truncated_by_global_history_limit(tmp_path) -> None:
    db_path = tmp_path / "rooflineos.db"
    init_db(db_path)
    log_simulation_run("telemetry_calibration", "h100_sxm_80gb", {}, {}, True, db_path=db_path)
    for _ in range(201):
        log_simulation_run("telemetry_calibration", "b200_192gb", {}, {}, True, db_path=db_path)
    latest = latest_runs_by_hardware(module="telemetry_calibration", db_path=db_path)
    assert {row["hardware_id"] for row in latest} == {"h100_sxm_80gb", "b200_192gb"}


def test_metrics_export_latest_calibration_with_provenance_labels() -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    source = "\n".join(json.dumps({
        "sample_id": f"s{i}", "timestamp": timestamp,
        "arithmetic_intensity_flops_per_byte": 2 + i,
        "achieved_tflops": 20 + 10 * i, "regime": "memory_bound",
        "kv_migration_latency_ms": 4 + i,
    }) for i in range(3))
    client = TestClient(app)
    imported = client.post("/api/v1/ledger/calibrate", json={
        "format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "calibration-fixture.jsonl",
        "source_ref": "https://telemetry.invalid/calibration-fixture.jsonl", "source_text": source,
    })
    assert imported.status_code == 200, imported.text
    receipt = imported.json()

    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain; version=0.0.4")
    body = response.text
    assert 'roofline_calibration_measured_b_eff_tb_s{hardware_id="h100_sxm_80gb"' in body
    assert receipt["source_sha256"] not in body
    assert 'source_verification="submitted_bytes_hash_pinned_origin_unverified"' in body
    assert 'telemetry_mode="operator_supplied_telemetry"' in body
    assert 'claims_allowed="false"' in body
    assert "roofline_calibration_measured_i_ridge_flops_per_byte" in body
    assert "roofline_calibration_measured_kv_migration_latency_ms" in body
    assert "roofline_calibration_drift_flag_count" in body


def test_metrics_export_omits_rejected_calibration_inputs() -> None:
    client = TestClient(app)
    rejected = client.post("/api/v1/ledger/calibrate", json={
        "format": "jsonl", "hardware_id": "h100_sxm_80gb", "source_name": "invalid.jsonl",
        "source_ref": "https://telemetry.invalid/invalid.jsonl", "source_text": "{}",
    })
    assert rejected.status_code == 422
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "telemetry_calibration_rejected" not in response.text
