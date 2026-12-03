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
            assert body["hysteresis"]["b_off"] > body["hysteresis"]["b_on"] >= 1


def test_mission_compare_export_and_live_verify():
    import io
    import zipfile

    with TestClient(app) as client:
        req = {
            "name": "Custom 70B Coding Fleet",
            "modality": "llm",
            "model_params_b": 70.0,
            "hardware_id": "b200_192gb",
            "num_devices": 4,
            "slo_ttft_ms": 400.0,
            "slo_tpot_ms": 30.0,
            "outlier_magnitude_x": 50.0,
            "target_bits": 4,
            "context_tokens": 131072,
        }

        # 1. Hardware Pareto comparison
        comp = client.post("/api/v1/mission/compare", json=req)
        assert comp.status_code == 200
        cdata = comp.json()
        assert cdata["claims_allowed"] is False
        assert len(cdata["candidates"]) >= 4
        assert cdata["recommended_hardware_id"] == cdata["candidates"][0]["hardware_id"]

        # 2. Turnkey ZIP bundle export
        exp = client.post("/api/v1/mission/export-bundle", json=req)
        assert exp.status_code == 200
        assert exp.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(exp.content)) as zf:
            names = set(zf.namelist())
            assert {
                "roofline-router.yaml",
                "launch.sh",
                "quant-recipe.json",
                "ADR.md",
                "README-DEPLOY.md",
                "monitoring/prometheus.yml",
                "monitoring/grafana-dashboard.json",
            } <= names
            assert "b200_192gb" in zf.read("roofline-router.yaml").decode()
            assert "roofline_policy_reloads_total" in zf.read("monitoring/grafana-dashboard.json").decode()

        # 3. Live in-process roofline-router verification with compiled B200 thresholds (21/28)
        ver = client.post("/api/v1/mission/verify-live", json=req)
        assert ver.status_code == 200
        vdata = ver.json()
        assert vdata["telemetry_mode"] == "live_router_in_process_proxy"
        assert vdata["claims_allowed"] is False
        assert vdata["compiled_hysteresis"] == {"b_on": 21, "b_off": 28}
        assert vdata["verified"] is True
        assert vdata["summary"]["speculation_toggles"] >= 1
        assert vdata["summary"]["prefix_hit_rate_pct"] > 50.0

