"""Tests for RooflineOS production hardening: readiness probe, WAL mode, security headers, request IDs, and rate limiting."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.middleware import SlidingWindowRateLimitMiddleware, parse_cors_origins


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

