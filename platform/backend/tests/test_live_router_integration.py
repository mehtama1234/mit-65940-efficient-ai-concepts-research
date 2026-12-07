"""End-to-end integration test: RooflineOS backend -> real roofline-router OpenAI proxy -> Prometheus parser."""
from fastapi.testclient import TestClient

from app.main import app


def test_live_router_end_to_end_integration(signed_auth):
    with TestClient(app) as client:
        assert client.post("/api/v1/serving/run-live-router-bench").status_code == 401
        r = client.post("/api/v1/serving/run-live-router-bench", headers=signed_auth(scopes=["serving:bench"]))
        assert r.status_code == 200
        body = r.json()
        assert body["telemetry_mode"] == "live_router_in_process_proxy"
        assert body["claims_allowed"] is False
        s = body["summary"]
        assert s["total_requests"] >= 60
        assert s["prefix_hit_rate_pct"] >= 80.0
        assert s["speculation_toggles"] >= 1
        assert "roofline_requests_total" in body["prometheus_metrics"]
        assert body["parsed_prometheus"].get("roofline_requests_total", 0) >= 60
