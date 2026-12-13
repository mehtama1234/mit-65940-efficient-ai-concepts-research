"""Contract tests for readiness probe failure, ledger pagination/diff/CSV hygiene, and serving validation boundaries."""
from __future__ import annotations

import csv
import io
import uuid

import pytest
from fastapi.testclient import TestClient

from app.db import log_simulation_run
from app.main import app
from app.routers.ledger import _safe_csv_cell


def test_readiness_probe_returns_503_when_db_health_check_fails(monkeypatch):
    def _boom():
        raise RuntimeError("sqlite database is locked")

    monkeypatch.setattr("app.main.db_health_check", _boom)
    with TestClient(app) as client:
        res = client.get("/api/v1/ready")
    assert res.status_code == 503
    body = res.json()
    assert body["status"] == "not_ready"
    assert "sqlite database is locked" in body["error"]


def test_ledger_runs_pagination_filtering_and_limit_bounds(signed_auth):
    tenant = f"tenant:ledger-filter-{uuid.uuid4().hex[:8]}"
    headers = signed_auth(tenant=tenant, scopes=["ledger:read"])

    id_pass_h100 = log_simulation_run(
        module="contract_filter_mod_a",
        hardware_id="h100_sxm_80gb",
        request_obj={"case": 1},
        summary_obj={"score": 10},
        passed_kill=True,
        owner_tenant_id=tenant,
        created_by_subject="user:ledger-test",
    )
    id_fail_h100 = log_simulation_run(
        module="contract_filter_mod_a",
        hardware_id="h100_sxm_80gb",
        request_obj={"case": 2},
        summary_obj={"score": 20},
        passed_kill=False,
        owner_tenant_id=tenant,
        created_by_subject="user:ledger-test",
    )
    id_pass_b200 = log_simulation_run(
        module="contract_filter_mod_b",
        hardware_id="b200_192gb",
        request_obj={"case": 3},
        summary_obj={"score": 30},
        passed_kill=True,
        owner_tenant_id=tenant,
        created_by_subject="user:ledger-test",
    )

    with TestClient(app) as client:
        # Limit pagination caps returned count
        paged = client.get("/api/v1/ledger/runs?limit=2", headers=headers)
        assert paged.status_code == 200
        assert len(paged.json()["runs"]) == 2

        # Filter by module + passed_only
        filtered_mod = client.get(
            "/api/v1/ledger/runs?module=contract_filter_mod_a&passed_only=true&limit=10",
            headers=headers,
        )
        assert filtered_mod.status_code == 200
        mod_ids = {r["id"] for r in filtered_mod.json()["runs"]}
        assert id_pass_h100 in mod_ids
        assert id_fail_h100 not in mod_ids
        assert id_pass_b200 not in mod_ids

        # Filter by hardware_id
        filtered_hw = client.get(
            "/api/v1/ledger/runs?hardware_id=b200_192gb&limit=10",
            headers=headers,
        )
        assert filtered_hw.status_code == 200
        hw_ids = {r["id"] for r in filtered_hw.json()["runs"]}
        assert id_pass_b200 in hw_ids
        assert id_pass_h100 not in hw_ids

        # Invalid limit bounds fail cleanly with 422
        assert client.get("/api/v1/ledger/runs?limit=0", headers=headers).status_code == 422
        assert client.get("/api/v1/ledger/runs?limit=201", headers=headers).status_code == 422


def test_ledger_replay_and_diff_lookup_404_handling(signed_auth):
    tenant = f"tenant:ledger-404-{uuid.uuid4().hex[:8]}"
    headers = signed_auth(tenant=tenant, scopes=["ledger:read"])
    existing_id = log_simulation_run(
        module="contract_replay_mod",
        hardware_id="h100_sxm_80gb",
        request_obj={"case": "existing"},
        summary_obj={"latency_ms": 12.5},
        passed_kill=True,
        owner_tenant_id=tenant,
        created_by_subject="user:ledger-test",
    )

    with TestClient(app) as client:
        # Both runs missing
        res_both = client.get("/api/v1/ledger/diff?run_a=99999998&run_b=99999999", headers=headers)
        assert res_both.status_code == 404

        # One run exists, second run missing
        res_one = client.get(f"/api/v1/ledger/diff?run_a={existing_id}&run_b=99999999", headers=headers)
        assert res_one.status_code == 404

        # Drift feedback replay lookup for missing run_id
        res_proposal = client.post(
            "/api/v1/ledger/propose-drift-feedback",
            json={
                "run_id": 99999999,
                "reason": "Observed unexpected latency regression during canary replay.",
                "disproof_signal": "triggers_disproof",
            },
            headers=headers,
        )
        assert res_proposal.status_code == 404


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("=CMD|' /C calc'!A0", "'=CMD|' /C calc'!A0"),
        ("+SUM(A1:A2)", "'+SUM(A1:A2)"),
        ("-2+3", "'-2+3"),
        ("@SUM(1+1)", "'@SUM(1+1)"),
        ("\t=1+1", "'\t=1+1"),
        ("\r=1+1", "'\r=1+1"),
        ("h100_sxm_80gb", "h100_sxm_80gb"),
        ("", ""),
        (None, None),
        (42, 42),
        (-3.5, -3.5),
        (True, True),
    ],
)
def test_safe_csv_cell_neutralizes_formula_prefixes_only(raw, expected):
    assert _safe_csv_cell(raw) == expected


def test_ledger_csv_export_headers_and_formula_injection_safety(signed_auth):
    tenant = f"tenant:ledger-csv-hygiene-{uuid.uuid4().hex[:8]}"
    headers = signed_auth(tenant=tenant, scopes=["ledger:read"])

    payloads = [
        "=CMD|' /C calc'!A0",
        "+1+1",
        "-2+3",
        "@SUM(1,2)",
        "\t=HYPERLINK(\"http://evil\")",
        "\r=IMPORTXML(\"http://evil\")",
    ]
    for idx, hw in enumerate(payloads):
        log_simulation_run(
            module="csv_hygiene_test",
            hardware_id=hw,
            request_obj={"idx": idx},
            summary_obj={"ok": True, "idx": idx},
            passed_kill=True,
            owner_tenant_id=tenant,
            created_by_subject="user:ledger-test",
        )

    with TestClient(app) as client:
        res = client.get("/api/v1/ledger/export.csv?module=csv_hygiene_test&limit=20", headers=headers)

    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert 'attachment; filename="rooflineos-audit-ledger.csv"' in res.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(res.text)))
    assert rows[0] == ["id", "created_at", "module", "hardware_id", "passed_kill_criteria", "summary_json"]
    data_rows = rows[1:]
    assert len(data_rows) == len(payloads)

    exported_hw = {row[3] for row in data_rows}
    for hw in payloads:
        assert f"'{hw}" in exported_hw
        assert hw not in exported_hw
    for row in data_rows:
        assert row[0].isdigit()
        assert row[2] == "csv_hygiene_test"


@pytest.mark.parametrize(
    "payload",
    [
        {"hardware_id": "nonexistent_gpu_9000"},
        {"hardware_id": ""},
        {"hardware_id": "h100_sxm_80gb", "num_gpus": -1},
        {"hardware_id": "h100_sxm_80gb", "num_gpus": 0},
        {"hardware_id": "h100_sxm_80gb", "num_gpus": 1024},
        {"hardware_id": "h100_sxm_80gb", "kv_block_size": -16},
        {"hardware_id": "h100_sxm_80gb", "kv_block_size": 0},
        {"hardware_id": "h100_sxm_80gb", "kv_block_size": 512},
        {"hardware_id": "h100_sxm_80gb", "model_params_b": -7.0},
        {"hardware_id": "h100_sxm_80gb", "model_params_b": 5000.0},
        {"hardware_id": "h100_sxm_80gb", "slo_ttft_ms": 5.0},
        {"hardware_id": "h100_sxm_80gb", "slo_tpot_ms": 1.0},
        {"hardware_id": "h100_sxm_80gb", "retrieval_head_ratio": 0.0},
        {"hardware_id": "h100_sxm_80gb", "retrieval_head_ratio": 1.5},
    ],
)
def test_serving_simulate_validation_boundaries_fail_with_4xx(signed_auth, payload):
    headers = signed_auth(scopes=["serving:simulate"])
    with TestClient(app) as client:
        res = client.post("/api/v1/serving/simulate", json=payload, headers=headers)
    assert 400 <= res.status_code < 500
    assert res.status_code == 422


@pytest.mark.parametrize(
    "query",
    [
        "hardware_id=unknown_chip",
        "hardware_id=h100_sxm_80gb&hidden_dim=0",
        "hardware_id=h100_sxm_80gb&hidden_dim=-128",
        "hardware_id=h100_sxm_80gb&seq_len=0",
        "hardware_id=h100_sxm_80gb&seq_len=-64",
    ],
)
def test_serving_roofline_validation_boundaries_fail_with_4xx(query):
    with TestClient(app) as client:
        res = client.get(f"/api/v1/serving/roofline?{query}")
    assert 400 <= res.status_code < 500
    assert res.status_code == 422


@pytest.mark.parametrize(
    "query",
    [
        "hardware_id=unknown_chip&max_ticks=3",
        "hardware_id=h100_sxm_80gb&max_ticks=0",
        "hardware_id=h100_sxm_80gb&max_ticks=-4",
        "hardware_id=h100_sxm_80gb&max_ticks=200",
    ],
)
def test_serving_stream_validation_boundaries_fail_with_4xx(query):
    with TestClient(app) as client:
        res = client.get(f"/api/v1/serving/stream?{query}")
    assert 400 <= res.status_code < 500
    assert res.status_code == 422
