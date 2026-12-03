"""Tests for the unified end-to-end RooflineOS Mission Compiler across all 4 flagship presets."""
from fastapi.testclient import TestClient

from app.main import app


def test_mission_compiler_all_presets():
    with TestClient(app) as client:
        r = client.get("/api/v1/mission/presets")
        assert r.status_code == 200
        presets = r.json()["presets"]
        assert len(presets) == 4

        for preset in presets:
            payload = {k: v for k, v in preset.items() if k != "preset_id"}
            res = client.post("/api/v1/mission/compile", json=payload)
            assert res.status_code == 200
            body = res.json()
            assert body["telemetry_mode"] == "simulated_physics_kernel"
            assert body["claims_allowed"] is False
            assert body["verdict"] == "READY_TO_DEPLOY"
            assert len(body["stages"]) >= 3
            assert body["artifacts"]["router_yaml"]
            assert body["artifacts"]["launch_sh"]
            assert "# RooflineOS Architecture Decision Record" in body["artifacts"]["adr_markdown"]
