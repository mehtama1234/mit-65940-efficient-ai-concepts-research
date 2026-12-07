from __future__ import annotations

import asyncio

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.services.loadtest import run_loadtest
from app.services.router_fleet import normalize_target, validate_policy


def test_router_target_and_policy_validation(monkeypatch) -> None:
    monkeypatch.setenv(
        "ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS",
        "http://router.local:8080,http://offline.local:8080",
    )
    assert normalize_target(" http://localhost:8080/ ") == "http://localhost:8080"
    for invalid in ("ftp://localhost", "http://user:pass@localhost", "http://localhost/path", "localhost:8080"):
        try:
            normalize_target(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid target {invalid}")
    validate_policy(0, 1, 16_384)
    for policy in ((2, 2, 4), (-1, 3, 4), (1, 3, 0)):
        try:
            validate_policy(*policy)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid policy {policy}")


def test_fleet_status_policy_partial_failure_and_audit(monkeypatch, signed_auth) -> None:
    import app.routers.serving as serving

    monkeypatch.setenv(
        "ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS",
        "http://router.local:8080,http://offline.local:8080",
    )

    policy_posts = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "offline.local":
            return httpx.Response(503, text="offline")
        if request.url.path == "/admin/status":
            return httpx.Response(200, json={"policy": {"low": 18, "high": 24}})
        if request.url.path == "/metrics":
            return httpx.Response(200, text="roofline_requests_total 3\n")
        if request.url.path == "/admin/policy":
            policy_posts.append(request)
            return httpx.Response(200, json={"ok": True, "reloads": 1})
        return httpx.Response(404)

    original = serving.httpx.AsyncClient

    def client_factory(*, timeout, follow_redirects):
        return original(timeout=timeout, follow_redirects=follow_redirects, transport=httpx.MockTransport(handler))

    monkeypatch.setattr(serving.httpx, "AsyncClient", client_factory)
    logged = []
    monkeypatch.setattr(serving, "log_simulation_run", lambda **kwargs: logged.append(kwargs) or len(logged))
    client = TestClient(app)
    assert client.post("/api/v1/serving/fleet/status", json={"targets": ["http://router.local:8080"]}).status_code == 401
    assert client.post("/api/v1/serving/fleet/policy", json={"targets": ["http://router.local:8080"], "b_on": 16, "b_off": 22, "prefix_chars": 768}).status_code == 401
    fleet_read = signed_auth(scopes=["serving:fleet-read"])
    fleet_policy = signed_auth(scopes=["serving:fleet-policy"])
    status = client.post("/api/v1/serving/fleet/status", json={"targets": ["http://router.local:8080"]}, headers=fleet_read)
    assert status.status_code == 200
    assert status.json()["claims_allowed"] is False
    assert status.json()["targets"][0]["ok"] is True
    assert "roofline_requests_total" in status.json()["targets"][0]["metrics"]
    partial = client.post("/api/v1/serving/fleet/status", json={"targets": ["http://router.local:8080", "http://offline.local:8080"]}, headers=fleet_read)
    assert partial.status_code == 200 and partial.json()["ok"] is False
    assert partial.json()["targets"][1]["status_error"]
    invalid = client.post("/api/v1/serving/fleet/policy", json={"targets": ["http://router.local"], "b_on": 24, "b_off": 18, "prefix_chars": 512}, headers=fleet_policy)
    assert invalid.status_code == 422
    denied = client.post("/api/v1/serving/fleet/policy", json={"targets": ["http://router.local:8080", "http://offline.local:8080"], "b_on": 16, "b_off": 22, "prefix_chars": 768}, headers=fleet_policy)
    assert denied.status_code == 503
    assert "authenticated approval" in denied.json()["detail"]
    assert policy_posts == []
    assert [entry["module"] for entry in logged] == ["router_fleet_status", "router_fleet_status", "router_fleet_policy_denied", "router_fleet_policy_denied"]
    assert all(entry["owner_tenant_id"] == "tenant:ledger-test" for entry in logged)
    assert all(entry["created_by_subject"] == "user:ledger-test" for entry in logged)
    assert all(entry["summary_obj"].get("write_attempted", False) is False for entry in logged[2:])


def test_router_fleet_rejects_unconfigured_target_before_network(monkeypatch, signed_auth) -> None:
    monkeypatch.setenv("ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS", "http://router.local:8080")
    client = TestClient(app)
    response = client.post(
        "/api/v1/serving/fleet/status",
        json={"targets": ["http://169.254.169.254:80"]},
        headers=signed_auth(scopes=["serving:fleet-read"]),
    )
    assert response.status_code == 422
    assert "not in ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS" in response.text


def test_openai_stream_loadtest_receipt() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        payload = request.read().decode()
        assert '"stream":true' in payload
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=(
            'data: {"choices":[{"delta":{"content":"Patch"}}]}\n\n'
            'data: {"choices":[{"delta":{"content":" tested."}}]}\n\n'
            'data: [DONE]\n\n'
        ).encode())

    def client_factory(*, timeout, follow_redirects):
        return httpx.AsyncClient(timeout=timeout, follow_redirects=follow_redirects, transport=httpx.MockTransport(handler))

    receipt = asyncio.run(run_loadtest("http://model.local:8080", requests_per_level=1,
                                       max_concurrency=3, client_factory=client_factory))
    assert receipt["telemetry_mode"] == "live_router_http"
    assert receipt["claims_allowed"] is False
    assert receipt["request_count"] == 60
    assert receipt["completed_count"] == 60
    assert receipt["tpot_ms"]["available"] is False
    assert receipt["stream_interchunk_ms"]["available"] is True
    assert len(receipt["trace_sha256"]) == 64
