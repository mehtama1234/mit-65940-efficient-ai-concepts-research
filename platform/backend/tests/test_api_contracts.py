"""End-to-end FastAPI TestClient contract tests across all RooflineOS routers."""
from fastapi.testclient import TestClient

from app.main import app


def test_all_api_endpoints(signed_auth):
    with TestClient(app) as client:
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        r = client.get("/api/v1/serving/roofline?hardware_id=h100_sxm_80gb")
        assert r.status_code == 200
        assert r.json()["flash_attention"]["reduction_x"] >= 15.0

        assert client.post("/api/v1/serving/simulate", json={"hardware_id": "h100_sxm_80gb", "num_gpus": 8}).status_code == 401
        r = client.post("/api/v1/serving/simulate", json={"hardware_id": "h100_sxm_80gb", "num_gpus": 8}, headers=signed_auth(scopes=["serving:simulate"]))
        assert r.status_code == 200
        body = r.json()
        assert body["telemetry_mode"] == "simulated_physics_kernel"
        assert "run_id" in body

        r = client.get("/api/v1/serving/stream?max_ticks=3")
        assert r.status_code == 200
        assert "event: tick" in r.text

        r = client.post("/api/v1/quant/compile", json={"outlier_magnitude_x": 50.0, "target_bits": 4}, headers=signed_auth(scopes=["quant:compile"]))
        assert r.status_code == 200
        assert len(r.json()["recipes"]) == 6

        r = client.post("/api/v1/edge/synthesize", json={"sram_budget_kb": 256, "enable_patch_inference": True}, headers=signed_auth(scopes=["edge:plan"]))
        assert r.status_code == 200
        assert r.json()["fits_sram"] is True

        r = client.post("/api/v1/cluster/plan", json={"mode": "pretrain", "model_params_b": 70, "num_gpus": 64}, headers=signed_auth(scopes=["cluster:plan"]))
        assert r.status_code == 200
        assert r.json()["pipeline_bubble_pct"] < 15.0

        r = client.get("/api/v1/knowledge/graph")
        assert r.status_code == 200
        kg = r.json()
        assert kg["counts"]["papers"] >= 21
        assert kg["counts"]["mml_packets"] >= 12
        assert kg["counts"]["labs"] >= 12
        assert kg["counts"]["products"] == 5

        public_runs = client.get("/api/v1/runs")
        assert all(run["module"] != "serving" for run in public_runs.json()["runs"])
        r = client.get("/api/v1/ledger/runs?module=serving", headers=signed_auth(scopes=["ledger:read"]))
        assert r.status_code == 200
        assert body["run_id"] in {run["id"] for run in r.json()["runs"]}
