"""Tests for the unified end-to-end RooflineOS Mission Compiler across all 4 flagship presets."""
import json
import os
from pathlib import Path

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


def _contract_mission_payload():
    atlas_root = Path(os.environ.get("FRONTIER_SIGNAL_ATLAS_ROOT", Path(__file__).resolve().parents[4] / "frontier-signal-atlas"))
    contract_root = atlas_root / "contracts/platform/v1"
    mission = json.loads((contract_root / "examples/mission-spec.json").read_text())
    evidence = json.loads((contract_root / "examples/evidence-bundle.json").read_text())
    mission["workload"] = {
        "family": "serving",
        "profile": {"profile_version": "rooflineos.serving.v1", "modality": "llm", "hardware_id": "h100_sxm_80gb", "model_params_b": 70, "num_devices": 8, "target_bits": 4, "context_tokens": 32768},
        "task_evaluation_ref": "eval-suite:agent-task-v1",
    }
    mission["constraints"] = [
        {"name": "ttft_ms", "operator": "lte", "value": 500, "unit": "ms"},
        {"name": "tpot_ms", "operator": "lte", "value": 35, "unit": "ms"},
    ]
    return {"mission_spec": mission, "evidence_bundles": [evidence]}


def test_contract_mission_compile_returns_valid_simulated_planbundle():
    from app.services.platform_contracts import validate_contract

    with TestClient(app) as client:
        response = client.post("/api/v1/mission/compile-contract", json=_contract_mission_payload())
    assert response.status_code == 200, response.text
    plan = response.json()
    validate_contract(plan)
    assert plan["contract_type"] == "PlanBundle"
    assert plan["selected_candidate_id"] is None
    assert plan["approval_required"] is True
    assert len(plan["candidates"]) >= 2
    assert sum(candidate["components"][0]["simulated_feasible"] for candidate in plan["candidates"]) >= 2
    assert plan["extensions"]["rooflineos"]["claims_allowed"] is False
    assert plan["extensions"]["rooflineos"]["telemetry_mode"] == "simulated_physics_kernel"
    assert all(metric["evidence_class"] == "simulated" for candidate in plan["candidates"] for metric in candidate["metrics"])
    assert plan["extensions"]["rooflineos"]["evidence_bundle_sha256"]["fixture:evidence:one"]


def test_contract_plan_identity_pins_evidence_content():
    payload = _contract_mission_payload()
    with TestClient(app) as client:
        first = client.post("/api/v1/mission/compile-contract", json=payload).json()
        same = client.post("/api/v1/mission/compile-contract", json=payload).json()
        payload["evidence_bundles"][0]["claims"][0]["disproof_test"] += " Additional falsification detail."
        changed = client.post("/api/v1/mission/compile-contract", json=payload).json()
    assert first["id"] == same["id"]
    assert first["id"] != changed["id"]


def test_contract_mission_compile_rejects_unresolved_evidence_and_unreviewed_sandbox():
    payload = _contract_mission_payload()
    with TestClient(app) as client:
        missing_evidence = json.loads(json.dumps(payload))
        missing_evidence["mission_spec"]["evidence_bundle_refs"] = ["evidence:missing"]
        response = client.post("/api/v1/mission/compile-contract", json=missing_evidence)
        assert response.status_code == 422

        sandbox_draft = json.loads(json.dumps(payload))
        sandbox_draft["mission_spec"]["risk_class"] = "sandbox_experiment"
        response = client.post("/api/v1/mission/compile-contract", json=sandbox_draft)
        assert response.status_code == 422

        no_task_evaluator = json.loads(json.dumps(payload))
        no_task_evaluator["mission_spec"]["workload"]["task_evaluation_ref"] = None
        response = client.post("/api/v1/mission/compile-contract", json=no_task_evaluator)
        assert response.status_code == 422


def test_contract_mission_compile_rejects_unsupported_family_and_hardware():
    payload = _contract_mission_payload()
    with TestClient(app) as client:
        unsupported_family = json.loads(json.dumps(payload))
        unsupported_family["mission_spec"]["workload"]["family"] = "visual_video"
        response = client.post("/api/v1/mission/compile-contract", json=unsupported_family)
        assert response.status_code == 422

        unsupported_hardware = json.loads(json.dumps(payload))
        unsupported_hardware["mission_spec"]["workload"]["profile"]["hardware_id"] = "unvalidated-accelerator"
        response = client.post("/api/v1/mission/compile-contract", json=unsupported_hardware)
        assert response.status_code == 422

        unsupported_profile = json.loads(json.dumps(payload))
        unsupported_profile["mission_spec"]["workload"]["profile"]["profile_version"] = "rooflineos.serving.v999"
        response = client.post("/api/v1/mission/compile-contract", json=unsupported_profile)
        assert response.status_code == 422

