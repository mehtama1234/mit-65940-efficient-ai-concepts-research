"""Tests for RooflineOS production hardening: readiness probe, WAL mode, security headers, request IDs, and rate limiting."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.middleware import (
    SlidingWindowRateLimitMiddleware,
    normalize_path_group,
    parse_cors_origins,
    record_http_metric,
    render_http_metrics_prometheus,
    reset_http_metrics,
)


def test_readiness_probe_and_wal_mode():
    with TestClient(app) as client:
        res = client.get("/api/v1/ready")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ready"
    assert body["database"] == "ok"
    assert body["journal_mode"] == "wal"
    assert "simulation_runs_count" in body
    assert "platform_contract_records_count" in body


def test_request_id_and_security_headers():
    with TestClient(app) as client:
        res_auto = client.get("/api/v1/ready")
        assert res_auto.headers.get("x-request-id")
        assert res_auto.headers.get("x-content-type-options") == "nosniff"
        assert res_auto.headers.get("x-frame-options") == "DENY"
        assert res_auto.headers.get("referrer-policy") == "no-referrer"

        res_echo = client.get("/api/v1/ready", headers={"X-Request-Id": "req-test-123"})
        assert res_echo.headers.get("x-request-id") == "req-test-123"


def test_cors_origins_env_parsing(monkeypatch):
    monkeypatch.delenv("ROOFLINE_CORS_ORIGINS", raising=False)
    defaults = parse_cors_origins()
    assert "http://localhost:3000" in defaults
    assert "*" not in defaults

    monkeypatch.setenv("ROOFLINE_CORS_ORIGINS", "https://studio.example.com, https://roofline.example.com")
    assert parse_cors_origins() == ["https://studio.example.com", "https://roofline.example.com"]


def test_sliding_window_rate_limit_enforces_429():
    mini = FastAPI()
    mini.add_middleware(SlidingWindowRateLimitMiddleware, max_rpm=2, window_seconds=60.0)

    @mini.post("/compute")
    def compute():
        return {"ok": True}

    with TestClient(mini) as client:
        assert client.post("/compute").status_code == 200
        assert client.post("/compute").status_code == 200
        limited = client.post("/compute")
        assert limited.status_code == 429
        assert "retry-after" in limited.headers


def test_unified_compose_healthcheck_and_cors_env_wiring():
    from pathlib import Path
    import yaml

    compose_path = Path(__file__).resolve().parents[2] / "deploy" / "docker-compose.unified.yml"
    compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    studio = compose["services"]["rooflineos-studio"]

    healthcheck = studio.get("healthcheck")
    assert isinstance(healthcheck, dict)
    test_cmd = healthcheck.get("test")
    test_str = " ".join(test_cmd) if isinstance(test_cmd, list) else str(test_cmd)
    assert "http://127.0.0.1:8000/api/v1/ready" in test_str

    env_entries = studio.get("environment", [])
    assert any(str(entry).startswith("ROOFLINE_CORS_ORIGINS=") for entry in env_entries)
    assert any(str(entry).startswith("ROOFLINE_RATE_LIMIT_RPM=") for entry in env_entries)


def test_http_red_path_normalization_bounds_cardinality():
    assert normalize_path_group("/api/v1/ledger/runs/42") == "/api/v1/ledger/runs/:id"
    assert normalize_path_group("/api/v1/ledger/runs/99999/") == "/api/v1/ledger/runs/:id"
    assert (
        normalize_path_group("/api/v1/missions/550e8400-e29b-41d4-a716-446655440000/status")
        == "/api/v1/missions/:id/status"
    )
    assert (
        normalize_path_group("/api/v1/artifacts/0123456789abcdef0123456789abcdef")
        == "/api/v1/artifacts/:id"
    )
    assert normalize_path_group("/api/v1/ready?verbose=1") == "/api/v1/ready"
    assert normalize_path_group("/") == "/"


def test_http_red_metrics_recording_and_prometheus_format():
    reset_http_metrics()
    record_http_metric("GET", "/api/v1/ledger/runs/42", 200, 12.5)
    record_http_metric("GET", "/api/v1/ledger/runs/99", 200, 7.5)
    record_http_metric("GET", "/api/v1/ledger/runs/100", 404, 3.0)

    prom = render_http_metrics_prometheus()
    assert "# TYPE roofline_http_requests_total counter" in prom
    assert "# TYPE roofline_http_request_duration_ms_sum counter" in prom
    assert "# TYPE roofline_http_request_duration_ms_count counter" in prom
    assert 'roofline_http_requests_total{method="GET",path_group="/api/v1/ledger/runs/:id",status_class="2xx"} 2' in prom
    assert 'roofline_http_requests_total{method="GET",path_group="/api/v1/ledger/runs/:id",status_class="4xx"} 1' in prom
    assert 'roofline_http_request_duration_ms_sum{method="GET",path_group="/api/v1/ledger/runs/:id"} 23' in prom
    assert 'roofline_http_request_duration_ms_count{method="GET",path_group="/api/v1/ledger/runs/:id"} 3' in prom
    assert "/42" not in prom
    assert "/99" not in prom
    assert "/100" not in prom


def test_metrics_endpoint_exposes_http_red_alongside_calibration_metrics(signed_auth):
    reset_http_metrics()
    with TestClient(app) as client:
        ready = client.get("/api/v1/ready")
        assert ready.status_code == 200
        client.get("/api/v1/ledger/runs/42", headers=signed_auth())

        unauth = client.get("/metrics")
        assert unauth.status_code == 401

        res = client.get("/metrics", headers=signed_auth())
        assert res.status_code == 200
        assert res.headers["content-type"].startswith("text/plain; version=0.0.4")
        body = res.text
        assert "# TYPE roofline_calibration_measured_b_eff_tb_s gauge" in body
        assert "# TYPE roofline_http_requests_total counter" in body
        assert 'roofline_http_requests_total{method="GET",path_group="/api/v1/ready",status_class="2xx"}' in body
        assert 'roofline_http_request_duration_ms_sum{method="GET",path_group="/api/v1/ready"}' in body
        assert 'roofline_http_request_duration_ms_count{method="GET",path_group="/api/v1/ready"}' in body
        assert 'path_group="/api/v1/ledger/runs/:id"' in body
        assert "/api/v1/ledger/runs/42" not in body


