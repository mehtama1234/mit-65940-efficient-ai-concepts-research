"""Tests for the unified end-to-end RooflineOS Mission Compiler across all 4 flagship presets."""
import json
import hashlib
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.main import app


def _configure_signed_identity(monkeypatch, *, scopes=None):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    issuer, audience = "https://identity.test", "rooflineos-test"
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "test")
    monkeypatch.setenv("PLATFORM_AUTH_ISSUER", issuer)
    monkeypatch.setenv("PLATFORM_AUTH_AUDIENCE", audience)
    monkeypatch.setenv("PLATFORM_AUTH_PUBLIC_KEY_PEM", public_pem)
    monkeypatch.delenv("PLATFORM_AUTH_JWKS_URL", raising=False)

    def token(*, signing_key=None, **overrides):
        claims = {
            "iss": issuer, "aud": audience, "sub": "user:integration-test",
            "tenant_id": "tenant:integration-test", "roles": ["operator"],
            "scopes": scopes if scopes is not None else [
                "task-eval:run", "mission:compile", "mission:read", "mission:verify",
            ],
            "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        }
        claims.update(overrides)
        return jwt.encode(claims, signing_key or private_pem, algorithm="RS256")

    return token


def test_signed_identity_accepts_overlapping_key_ids_and_rejects_unknown_kid(monkeypatch):
    from fastapi import HTTPException
    from app.services.identity import require_principal

    def key_pair():
        private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        private_pem = private.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
        ).decode()
        public_pem = private.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode()
        return private_pem, public_pem

    old_private, old_public = key_pair()
    new_private, new_public = key_pair()
    issuer, audience = "https://identity.rotation.test", "rooflineos-test"
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "test")
    monkeypatch.setenv("PLATFORM_AUTH_ISSUER", issuer)
    monkeypatch.setenv("PLATFORM_AUTH_AUDIENCE", audience)
    monkeypatch.delenv("PLATFORM_AUTH_PUBLIC_KEY_PEM", raising=False)
    monkeypatch.setenv("PLATFORM_AUTH_PUBLIC_KEYS_JSON", json.dumps({"old-2026-12": old_public, "new-2026-12": new_public}))
    monkeypatch.delenv("PLATFORM_AUTH_JWKS_URL", raising=False)

    def issue(private_key: str, kid: str) -> str:
        claims = {
            "iss": issuer, "aud": audience, "sub": "user:rotation-test",
            "tenant_id": "tenant:rotation-test", "roles": ["operator"],
            "scopes": ["mission:read"], "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        }
        return jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": kid})

    old_principal = require_principal(f"Bearer {issue(old_private, 'old-2026-12')}", "mission:read", required_role="operator")
    new_principal = require_principal(f"Bearer {issue(new_private, 'new-2026-12')}", "mission:read", required_role="operator")
    assert old_principal.subject == new_principal.subject == "user:rotation-test"
    assert old_principal.tenant_id == new_principal.tenant_id == "tenant:rotation-test"

    try:
        require_principal(f"Bearer {issue(old_private, 'retired-key')}", "mission:read", required_role="operator")
    except HTTPException as exc:
        assert exc.status_code == 401
        assert "unknown" in exc.detail
    else:
        raise AssertionError("unknown key ID was accepted")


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
            assert body["deployment_authorized"] is False
            assert body["verdict"] == "SIMULATED_FEASIBLE"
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
        assert cdata["deployment_authorized"] is False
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
        assert vdata["deployment_authorized"] is False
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
        "profile": {"profile_version": "rooflineos.serving.v1", "modality": "llm", "hardware_id": "h100_sxm_80gb", "model_params_b": 70, "num_devices": 8, "target_bits": 4, "context_tokens": 32768, "task_evaluation_sha256": "a" * 64, "task_evaluation_case_count": 10},
        "task_evaluation_ref": "eval-suite:agent-task-v1",
    }
    mission["constraints"] = [
        {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio"},
        {"name": "ttft_ms", "operator": "lte", "value": 500, "unit": "ms"},
        {"name": "tpot_ms", "operator": "lte", "value": 35, "unit": "ms"},
    ]
    return {"mission_spec": mission, "evidence_bundles": [evidence]}


def test_contract_mission_compile_returns_valid_simulated_planbundle(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "compile-contract.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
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


def _precision_contract_mission_payload():
    payload = _contract_mission_payload()
    mission = payload["mission_spec"]
    evidence = payload["evidence_bundles"][0]
    hashes = ["b" * 64, "c" * 64, "d" * 64]
    evidence["sources"] = [
        {**evidence["sources"][0], "source_id": f"fixture:precision:{i}", "sha256": value}
        for i, value in enumerate(hashes)
    ]
    mission["workload"] = {
        "family": "precision",
        "profile": {
            "profile_version": "rooflineos.precision.v1", "model_family": "llm_32b", "modality": "llm",
            "hardware_id": "h100_sxm_80gb", "model_params_b": 32, "num_devices": 1,
            "target_bits": 4, "alpha": 0.5, "outlier_magnitude_x": 50,
            "source_checkpoint_sha256": hashes[0], "calibration_data_sha256": hashes[1],
            "task_evaluation_sha256": hashes[2], "task_evaluation_case_count": 10,
            "compiler_id": "declared-tensorrt-llm", "compiler_version": "declared-1.0",
        },
        "task_evaluation_ref": "eval-suite:precision-task-v1",
    }
    mission["constraints"] = [
        {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio"},
        {"name": "weight_memory_gb", "operator": "lte", "value": 40, "unit": "GB"},
    ]
    return payload


def test_precision_contract_mission_compiles_held_estimate_only_plan(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "precision-compile.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        response = client.post("/api/v1/mission/compile-contract", json=_precision_contract_mission_payload())
    assert response.status_code == 200, response.text
    plan = response.json()
    validate_contract(plan)
    assert len(plan["candidates"]) == 6
    assert plan["selected_candidate_id"] is None and plan["approval_required"] is True
    assert plan["extensions"]["rooflineos"]["telemetry_mode"] == "simulated_precision_recipe_planner"
    assert plan["extensions"]["rooflineos"]["claims_allowed"] is False
    assert plan["extensions"]["rooflineos"]["execution_authorized"] is False
    assert sum(candidate["components"][0]["simulated_feasible"] for candidate in plan["candidates"]) >= 2
    for candidate in plan["candidates"]:
        component = candidate["components"][0]
        assert component["execution_authorized"] is False
        metrics = {item["metric"]: item for item in candidate["metrics"]}
        assert metrics["synthetic_output_mse"]["evidence_class"] == "simulated"
        assert metrics["task_quality"]["availability"] == "unavailable"
        assert metrics["compile_success"]["availability"] == "unavailable"


def test_precision_contract_rejects_unpinned_inputs_and_unknown_profile_fields(monkeypatch):
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        unpinned = _precision_contract_mission_payload()
        unpinned["evidence_bundles"][0]["sources"] = unpinned["evidence_bundles"][0]["sources"][:1]
        response = client.post("/api/v1/mission/compile-contract", json=unpinned)
        assert response.status_code == 422

        extra = _precision_contract_mission_payload()
        extra["mission_spec"]["workload"]["profile"]["target_quality"] = 0.9
        response = client.post("/api/v1/mission/compile-contract", json=extra)
        assert response.status_code == 422


def _edge_contract_mission_payload():
    payload = _contract_mission_payload()
    mission = payload["mission_spec"]
    evidence = payload["evidence_bundles"][0]
    hashes = ["e" * 64, "f" * 64, "1" * 64]
    evidence["sources"] = [
        {**evidence["sources"][0], "source_id": f"fixture:edge:{i}", "sha256": value}
        for i, value in enumerate(hashes)
    ]
    mission["workload"] = {
        "family": "edge_robotics",
        "profile": {
            "profile_version": "rooflineos.edge.v1", "board_id": "operator-declared-board-v1",
            "compiler_id": "operator-declared-tinyengine", "compiler_version": "declared-1.0",
            "model_artifact_sha256": hashes[0], "sensor_workload_sha256": hashes[1],
            "task_evaluation_sha256": hashes[2], "task_evaluation_case_count": 12,
            "flash_budget_kb": 1024, "sram_budget_kb": 256, "latency_budget_ms": 50,
            "input_resolution": 224, "num_target_devices": 1,
        },
        "task_evaluation_ref": "eval-suite:edge-control-v1",
    }
    mission["constraints"] = [
        {"name": "task_quality", "operator": "gte", "value": 0.9, "unit": "ratio"},
        {"name": "flash_budget_kb", "operator": "lte", "value": 1024, "unit": "KB"},
        {"name": "sram_budget_kb", "operator": "lte", "value": 256, "unit": "KB"},
        {"name": "latency_ms", "operator": "lte", "value": 50, "unit": "ms"},
    ]
    return payload


def test_edge_contract_mission_compiles_held_simulated_alternatives(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "edge-compile.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        response = client.post("/api/v1/mission/compile-contract", json=_edge_contract_mission_payload())
    assert response.status_code == 200, response.text
    plan = response.json()
    validate_contract(plan)
    assert len(plan["candidates"]) == 4
    assert plan["selected_candidate_id"] is None and plan["approval_required"] is True
    assert plan["extensions"]["rooflineos"]["telemetry_mode"] == "simulated_edge_planner"
    assert plan["extensions"]["rooflineos"]["execution_authorized"] is False
    assert plan["extensions"]["rooflineos"]["target_identity_verified"] is False
    assert sum(candidate["components"][0]["simulated_feasible"] for candidate in plan["candidates"]) == 2
    for candidate in plan["candidates"]:
        assert candidate["components"][0]["execution_authorized"] is False
        metrics = {item["metric"]: item for item in candidate["metrics"]}
        assert metrics["estimated_latency"]["evidence_class"] == "simulated"
        assert metrics["task_quality"]["availability"] == "unavailable"
        assert metrics["compile_success"]["availability"] == "unavailable"


def test_edge_contract_rejects_hashes_without_evidence_sources(monkeypatch):
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        payload = _edge_contract_mission_payload()
        payload["evidence_bundles"][0]["sources"] = payload["evidence_bundles"][0]["sources"][:2]
        response = client.post("/api/v1/mission/compile-contract", json=payload)
    assert response.status_code == 422


def _visual_contract_mission_payload():
    payload = _contract_mission_payload()
    mission = payload["mission_spec"]
    evidence = payload["evidence_bundles"][0]
    hashes = ["2" * 64, "3" * 64, "4" * 64]
    evidence["sources"] = [
        {**evidence["sources"][0], "source_id": f"fixture:visual:{i}", "sha256": value}
        for i, value in enumerate(hashes)
    ]
    mission["workload"] = {
        "family": "visual_video",
        "profile": {
            "profile_version": "rooflineos.visual.v1", "model_id": "operator-declared-visual-model",
            "model_checkpoint_sha256": hashes[0], "input_assets_sha256": hashes[1],
            "task_evaluation_sha256": hashes[2], "task_evaluation_case_count": 8,
            "target_device_id": "operator-declared-visual-device", "runtime_id": "runtime-label",
            "runtime_version": "declared-1.0", "resolution": 512, "dcae_factor": 32,
            "video_frames": 1, "model_params_b": 1.6, "generation_paradigm": "diffusion_dit",
            "denoise_steps": 4, "target_vram_gb": 16,
        },
        "task_evaluation_ref": "eval-suite:visual-clip-v1",
    }
    mission["constraints"] = [
        {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio"},
        {"name": "vram_gb", "operator": "lte", "value": 16, "unit": "GB"},
        {"name": "latency_ms", "operator": "lte", "value": 1000, "unit": "ms"},
    ]
    return payload


def test_visual_contract_mission_compiles_held_simulated_alternatives(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "visual-compile.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        response = client.post("/api/v1/mission/compile-contract", json=_visual_contract_mission_payload())
    assert response.status_code == 200, response.text
    plan = response.json()
    validate_contract(plan)
    assert len(plan["candidates"]) == 4
    assert plan["selected_candidate_id"] is None and plan["approval_required"] is True
    assert plan["extensions"]["rooflineos"]["telemetry_mode"] == "simulated_visual_planner"
    assert plan["extensions"]["rooflineos"]["execution_authorized"] is False
    assert plan["extensions"]["rooflineos"]["target_identity_verified"] is False
    assert sum(candidate["components"][0]["simulated_feasible"] for candidate in plan["candidates"]) >= 2
    for candidate in plan["candidates"]:
        assert candidate["components"][0]["execution_authorized"] is False
        metrics = {item["metric"]: item for item in candidate["metrics"]}
        assert metrics["estimated_vram"]["evidence_class"] == "simulated"
        assert metrics["task_quality"]["availability"] == "unavailable"
        assert metrics["compile_success"]["availability"] == "unavailable"


def test_visual_contract_rejects_unpinned_source_assets(monkeypatch):
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        payload = _visual_contract_mission_payload()
        payload["evidence_bundles"][0]["sources"] = payload["evidence_bundles"][0]["sources"][:2]
        response = client.post("/api/v1/mission/compile-contract", json=payload)
    assert response.status_code == 422


def _training_contract_mission_payload(mode="pretrain"):
    payload = _contract_mission_payload()
    mission = payload["mission_spec"]
    evidence = payload["evidence_bundles"][0]
    hashes = ["5" * 64, "6" * 64, "7" * 64]
    evidence["sources"] = [
        {**evidence["sources"][0], "source_id": f"fixture:training:{i}", "sha256": value}
        for i, value in enumerate(hashes)
    ]
    profile = {
        "profile_version": "rooflineos.training.v1", "model_id": "operator-declared-training-model",
        "model_checkpoint_sha256": hashes[0], "dataset_split_sha256": hashes[1],
        "task_evaluation_sha256": hashes[2], "task_evaluation_case_count": 20,
        "cluster_id": "operator-declared-cluster", "framework_id": "pytorch", "framework_version": "declared-2.0",
        "mode": mode, "model_params_b": 70 if mode == "pretrain" else 7, "gpu_hbm_gb": 80,
    }
    mission["workload"] = {"family": "training_adaptation", "profile": profile,
                           "task_evaluation_ref": "eval-suite:heldout-training-v1"}
    if mode == "pretrain":
        profile.update({
            "num_gpus": 64, "gpus_per_node": 8, "intra_node_bw_gbps": 900,
            "inter_node_bw_gbps": 50, "microbatches": 48,
        })
        memory_name = "hbm_per_gpu_gb"
    else:
        memory_name = "memory_gb"
    mission["constraints"] = [
        {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio"},
        {"name": memory_name, "operator": "lte", "value": 80, "unit": "GB"},
    ]
    return payload


def test_training_contract_compiles_held_pretrain_precision_alternatives(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "training-pretrain.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        response = client.post("/api/v1/mission/compile-contract", json=_training_contract_mission_payload())
    assert response.status_code == 200, response.text
    plan = response.json()
    validate_contract(plan)
    assert len(plan["candidates"]) == 3
    assert plan["selected_candidate_id"] is None and plan["approval_required"] is True
    assert plan["extensions"]["rooflineos"]["telemetry_mode"] == "simulated_training_planner"
    assert plan["extensions"]["rooflineos"]["execution_authorized"] is False
    assert sum(candidate["components"][0]["simulated_feasible"] for candidate in plan["candidates"]) >= 2
    for candidate in plan["candidates"]:
        assert candidate["components"][0]["execution_authorized"] is False
        metrics = {item["metric"]: item for item in candidate["metrics"]}
        assert metrics["estimated_hbm_per_gpu"]["evidence_class"] == "simulated"
        assert metrics["task_quality"]["availability"] == "unavailable"
        assert metrics["step_time"]["availability"] == "unavailable"


def test_training_contract_compiles_held_posttrain_recipes(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "training-posttrain.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        response = client.post("/api/v1/mission/compile-contract", json=_training_contract_mission_payload("posttrain"))
    assert response.status_code == 200, response.text
    plan = response.json()
    validate_contract(plan)
    assert len(plan["candidates"]) == 3
    methods = {candidate["components"][0]["method"] for candidate in plan["candidates"]}
    assert methods == {"full_finetune", "lora_fp16", "qlora_4bit"}
    assert plan["selected_candidate_id"] is None and plan["approval_required"] is True
    for candidate in plan["candidates"]:
        metrics = {item["metric"]: item for item in candidate["metrics"]}
        assert metrics["estimated_memory"]["evidence_class"] == "simulated"
        assert metrics["task_quality"]["availability"] == "unavailable"
        assert metrics["convergence"]["availability"] == "unavailable"


def test_training_contract_rejects_unpinned_dataset_split(monkeypatch):
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        payload = _training_contract_mission_payload()
        payload["evidence_bundles"][0]["sources"] = payload["evidence_bundles"][0]["sources"][:2]
        response = client.post("/api/v1/mission/compile-contract", json=payload)
    assert response.status_code == 422


def test_compile_session_cookie_requires_origin_bound_csrf_and_only_emits_held_plan(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router

    db_path = tmp_path / "compile-session.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    make_token = _configure_signed_identity(monkeypatch)
    token = make_token()
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    monkeypatch.setenv("ROOFLINEOS_SESSION_ORIGIN", "https://roofline.example")
    monkeypatch.setenv("ROOFLINEOS_COMPILE_CSRF_SECRET", "c" * 48)
    wrong_scope_token = make_token(scopes=["mission:read"])

    with TestClient(app) as browser:
        assert browser.get("/api/v1/mission/session/csrf").status_code == 401
        browser.cookies.set("rooflineos_compile_session", wrong_scope_token)
        assert browser.get("/api/v1/mission/session/csrf").status_code == 403
        browser.cookies.set("rooflineos_compile_session", token)
        csrf_response = browser.get("/api/v1/mission/session/csrf")
        assert csrf_response.status_code == 200, csrf_response.text
        assert csrf_response.headers["cache-control"] == "no-store"
        csrf_token = csrf_response.json()["csrf_token"]
        path = "/api/v1/mission/compile-contract"
        payload = _contract_mission_payload()
        origin = {"Origin": "https://roofline.example"}
        assert browser.post(path, json=payload, headers=origin).status_code == 403
        assert browser.post(path, json=payload, headers={**origin, "X-CSRF-Token": csrf_token + "x"}).status_code == 403
        cross_origin = {"Origin": "https://attacker.example", "X-CSRF-Token": csrf_token}
        assert browser.post(path, json=payload, headers=cross_origin).status_code == 403
        compiled = browser.post(path, json=payload, headers={**origin, "X-CSRF-Token": csrf_token})

    assert compiled.status_code == 200, compiled.text
    plan = compiled.json()
    assert plan["selected_candidate_id"] is None
    assert plan["approval_required"] is True
    assert plan["extensions"]["rooflineos"]["claims_allowed"] is False


def test_compile_session_cookie_fails_closed_without_csrf_configuration(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router

    db_path = tmp_path / "compile-session-unconfigured.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    token = _configure_signed_identity(monkeypatch)()
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    monkeypatch.delenv("ROOFLINEOS_SESSION_ORIGIN", raising=False)
    monkeypatch.delenv("ROOFLINEOS_COMPILE_CSRF_SECRET", raising=False)
    with TestClient(app) as browser:
        browser.cookies.set("rooflineos_compile_session", token)
        response = browser.get("/api/v1/mission/session/csrf")
    assert response.status_code == 503


def test_operator_task_report_is_pinned_idempotent_and_never_authorizes(tmp_path, monkeypatch):
    from app.db import init_db, platform_contract_records, platform_contracts_by_parent
    from app.routers import mission as mission_router

    db_path = tmp_path / "task-evaluation.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    make_token = _configure_signed_identity(monkeypatch)
    token = make_token()
    payload = _contract_mission_payload()
    with TestClient(app) as unauthenticated:
        compiled = unauthenticated.post("/api/v1/mission/compile-contract", json=payload,
                                        headers={"Authorization": f"Bearer {token}"})
        assert compiled.status_code == 200, compiled.text
        plan = compiled.json()
        candidate = next(item for item in plan["candidates"] if item["components"][0]["simulated_feasible"])
        path = f"/api/v1/mission/contracts/{plan['id']}/import-task-evaluation"
        unauthorized_report = {
            "candidate_id": candidate["candidate_id"], "idempotency_key": "unauthorized",
            "task_evaluation_ref": "eval-suite:agent-task-v1", "suite_sha256": "a" * 64,
            "target_id": "target", "evaluator_revision": "revision",
            "results": [{"case_id": f"case-{i}", "passed": True} for i in range(10)],
        }
        assert unauthenticated.post(path, json=unauthorized_report).status_code == 401
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": "Bearer invalid"}).status_code == 401
        no_scope = make_token(scopes=["fabric:plan"])
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {no_scope}"}).status_code == 403
        no_role = make_token(roles=["reviewer"])
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {no_role}"}).status_code == 403
        wrong_audience = make_token(aud="another-service")
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {wrong_audience}"}).status_code == 401
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {make_token(iss='https://wrong-issuer.test')}"}).status_code == 401
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {make_token(exp=datetime.now(timezone.utc) - timedelta(minutes=1))}"}).status_code == 401
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {make_token(tenant_id=None)}"}).status_code == 401
        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
        ).decode()
        forged = make_token(signing_key=other_key)
        assert unauthenticated.post(path, json=unauthorized_report, headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        candidate = next(item for item in plan["candidates"] if item["components"][0]["simulated_feasible"])
        report = {
            "candidate_id": candidate["candidate_id"],
            "idempotency_key": "task-report-one",
            "task_evaluation_ref": "eval-suite:agent-task-v1",
            "suite_sha256": "a" * 64,
            "target_id": "operator-named-target",
            "evaluator_revision": "eval-runner@abc123",
            "results": [{"case_id": f"case-{i}", "passed": i < 9} for i in range(10)],
        }
        path = f"/api/v1/mission/contracts/{plan['id']}/import-task-evaluation"
        imported = client.post(path, json=report)
        assert imported.status_code == 200, imported.text
        body = imported.json()
        run = body["experiment_run"]
        receipt = body["decision_receipt"]
        assert run["status"] == "passed"
        assert run["environment"] == {"mode": "external_observation", "host": {"target_id": "operator-named-target"}}
        task_extension = run["extensions"]["rooflineos"]
        assert task_extension["report_origin"] == "operator_import"
        assert task_extension["report_origin_verified"] is False
        assert task_extension["operator_supplied_report"] is True
        observation = run["observations"][0]
        assert observation["value"] == 0.9 and observation["evidence_class"] == "operator_supplied"
        assert run["extensions"]["rooflineos"]["target_identity_verified"] is False
        latency = next(item for item in run["observations"] if item["metric"] == "evaluator_client_round_trip_p95")
        assert latency["availability"] == "unavailable" and latency["evidence_class"] == "unavailable"
        assert run["extensions"]["rooflineos"]["latency_summary"]["sample_count"] == 0
        auth = run["extensions"]["rooflineos"]["operator_authentication"]
        assert auth["mechanism"] == "jwt_rs256" and auth["credential_validated"] is True
        assert auth["subject"] == "user:integration-test" and auth["tenant_id"] == "tenant:integration-test"
        assert "task-eval:run" in auth["scopes"] and auth["signed_subject_claim_verified"] is True
        assert auth["individual_identity_verified"] is False
        assert auth["tenant_isolation_enforced"] is False
        assert run["artifacts"][0]["sha256"] == receipt["extensions"]["rooflineos"]["task_report_sha256"]
        assert receipt["decision"] == "hold" and receipt["claims_allowed"] is False
        assert receipt["gate_status"] == "human_review_required"
        assert client.post(path, json=report).json() == body
        changed = {**report, "results": [{"case_id": f"case-x-{i}", "passed": False} for i in range(10)]}
        assert client.post(path, json=changed).status_code == 409
        mismatched_suite = {**report, "idempotency_key": "different", "task_evaluation_ref": "eval-suite:other"}
        assert client.post(path, json=mismatched_suite).status_code == 422
        mismatched_hash = {**report, "idempotency_key": "wrong-hash", "suite_sha256": "b" * 64}
        assert client.post(path, json=mismatched_hash).status_code == 422
        duplicate_cases = {**report, "idempotency_key": "duplicate", "results": [{"case_id": "same", "passed": True}, {"case_id": "same", "passed": False}]}
        assert client.post(path, json=duplicate_cases).status_code == 422
        partial = {**report, "idempotency_key": "partial", "results": [{"case_id": "only-one", "passed": True}]}
        assert client.post(path, json=partial).status_code == 422
        failing = {**report, "idempotency_key": "below-floor", "results": [{"case_id": f"fail-{i}", "passed": False} for i in range(10)]}
        failed = client.post(path, json=failing)
        assert failed.status_code == 200
        assert failed.json()["experiment_run"]["status"] == "failed"
        assert failed.json()["decision_receipt"]["decision"] == "hold"
        oversized = {**report, "idempotency_key": "oversized", "results": [{"case_id": f"{i}-{'x' * (158 - len(str(i))) }", "passed": True} for i in range(6000)]}
        assert client.post(path, json=oversized).status_code == 413

        missing_quality_floor = _contract_mission_payload()
        missing_quality_floor["mission_spec"]["constraints"] = [item for item in missing_quality_floor["mission_spec"]["constraints"] if item["name"] != "task_quality"]
        assert client.post("/api/v1/mission/compile-contract", json=missing_quality_floor).status_code == 422

    assert platform_contract_records(run["id"], owner_tenant_id="tenant:integration-test", db_path=db_path)
    assert platform_contracts_by_parent(plan["id"], "ExperimentRun", owner_tenant_id="tenant:integration-test", db_path=db_path)[0]["contract"] == run


def test_task_evaluation_write_paths_fail_closed_without_identity_configuration(monkeypatch):
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "test")
    monkeypatch.delenv("PLATFORM_AUTH_ISSUER", raising=False)
    monkeypatch.delenv("PLATFORM_AUTH_AUDIENCE", raising=False)
    monkeypatch.delenv("PLATFORM_AUTH_PUBLIC_KEY_PEM", raising=False)
    with TestClient(app) as client:
        response = client.post("/api/v1/mission/contracts/unknown/import-task-evaluation", json={
            "candidate_id": "candidate", "idempotency_key": "disabled", "task_evaluation_ref": "suite",
            "suite_sha256": "a" * 64, "target_id": "target", "evaluator_revision": "revision",
            "results": [{"case_id": "case", "passed": True}],
        })
        run_response = client.post("/api/v1/mission/contracts/unknown/run-task-evaluation", json={
            "candidate_id": "candidate", "idempotency_key": "disabled", "suite": {"cases": []},
            "target_url": "http://127.0.0.1:8080", "target_id": "target", "model_id": "model",
        })
    assert response.status_code == 503
    assert "disabled" in response.json()["detail"]
    assert run_response.status_code == 503
    monkeypatch.setenv("PLATFORM_AUTH_ISSUER", "https://identity.test")
    monkeypatch.setenv("PLATFORM_AUTH_AUDIENCE", "rooflineos-test")
    with TestClient(app) as client:
        short_token = client.post("/api/v1/mission/contracts/unknown/import-task-evaluation", json={
            "candidate_id": "candidate", "idempotency_key": "short", "task_evaluation_ref": "suite",
            "suite_sha256": "a" * 64, "target_id": "target", "evaluator_revision": "revision",
            "results": [{"case_id": "case", "passed": True}],
        })
    assert short_token.status_code == 503


def test_task_evaluation_writes_are_disabled_outside_local_and_test_profiles(monkeypatch):
    make_token = _configure_signed_identity(monkeypatch)
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    with TestClient(app, headers={"Authorization": f"Bearer {make_token()}"}) as client:
        response = client.post("/api/v1/mission/contracts/unknown/import-task-evaluation", json={
            "candidate_id": "candidate", "idempotency_key": "production-disabled", "task_evaluation_ref": "suite",
            "suite_sha256": "a" * 64, "target_id": "target", "evaluator_revision": "revision",
            "results": [{"case_id": "case", "passed": True}],
        })
    assert response.status_code == 503
    assert "outside explicit local or test profiles" in response.json()["detail"]


def test_task_suite_execution_creates_auditable_hold_receipt_and_reuses_idempotent_run(tmp_path, monkeypatch):
    import httpx
    from app.db import init_db
    from app.routers import mission as mission_router
    from app.services import task_evaluator

    db_path = tmp_path / "executed-task-suite.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    monkeypatch.setattr(mission_router, "producer_revision", lambda: "test-evaluator-revision")
    report_private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    report_private_pem = report_private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    report_public_pem = report_private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    monkeypatch.setenv("ROOFLINEOS_REPORT_SIGNING_PRIVATE_KEY_PEM", report_private_pem)
    monkeypatch.setenv("ROOFLINEOS_REPORT_SIGNING_KEY_ID", "test-report-key-1")
    monkeypatch.setenv("ROOFLINEOS_REPORT_ISSUER", "https://rooflineos-reports.test")
    monkeypatch.setenv("ROOFLINEOS_REPORT_AUDIENCE", "atlas-agentos-report-test")
    monkeypatch.setenv("ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS", "http://127.0.0.1:8080")
    monkeypatch.setenv("ROOFLINE_TASK_EVALUATION_API_KEY", "test-only-secret")
    token = _configure_signed_identity(monkeypatch)()

    suite = {
        "suite_id": "eval-suite:agent-task-v1", "version": "1.0.0",
        "cases": [
            {"case_id": "alpha", "prompt": "Return alpha", "expected_substrings": ["alpha"]},
            {"case_id": "beta", "prompt": "Return beta", "expected_substrings": ["beta"]},
        ],
    }
    suite_bytes = json.dumps(suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    payload = _contract_mission_payload()
    payload["mission_spec"]["workload"]["profile"]["task_evaluation_case_count"] = 2
    payload["mission_spec"]["workload"]["profile"]["task_evaluation_sha256"] = hashlib.sha256(suite_bytes).hexdigest()

    requests = []
    async_client = httpx.AsyncClient
    fail_runtime = False

    def handler(request):
        if fail_runtime:
            return httpx.Response(503, json={"error": "test runtime failure"})
        requests.append(request)
        body = json.loads(request.read())
        output = "alpha answer" if "Return alpha" in body["messages"][0]["content"] else "beta answer"
        return httpx.Response(200, json={"choices": [{"message": {"content": output}}]})

    def client_factory(**kwargs):
        return async_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(task_evaluator.httpx, "AsyncClient", client_factory)
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        compiled = client.post("/api/v1/mission/compile-contract", json=payload)
        assert compiled.status_code == 200, compiled.text
        plan = compiled.json()
        candidate = next(item for item in plan["candidates"] if item["components"][0]["simulated_feasible"])
        request = {
            "candidate_id": candidate["candidate_id"], "idempotency_key": "task-suite-run-one",
            "suite": suite, "target_url": "http://127.0.0.1:8080", "target_id": "test-router", "model_id": "test-model",
        }
        path = f"/api/v1/mission/contracts/{plan['id']}/run-task-evaluation"
        with TestClient(app) as unauthenticated:
            assert unauthenticated.post(path, json=request).status_code == 401
            assert unauthenticated.post(path, json=request, headers={"Authorization": "Bearer invalid"}).status_code == 401
        first = client.post(path, json=request)
        assert first.status_code == 200, first.text
        body = first.json()
        run, receipt = body["experiment_run"], body["decision_receipt"]
        assert len(requests) == 2
        assert run["status"] == "passed"
        assert run["environment"]["mode"] == "external_observation"
        assert run["budgets"]["tool_calls"] == 2
        task_extension = run["extensions"]["rooflineos"]
        attestation = jwt.decode(
            task_extension["report_attestation"], report_public_pem, algorithms=["RS256"],
            issuer="https://rooflineos-reports.test", audience="atlas-agentos-report-test",
        )
        assert attestation["sub"] == "service:rooflineos-task-evaluator"
        assert attestation["report_sha256"] == run["artifacts"][0]["sha256"]
        assert attestation["mission_ref"] == run["mission_ref"] and attestation["plan_ref"] == run["plan_ref"]
        assert attestation["run_ref"] == run["id"] and attestation["report_origin"] == "rooflineos_task_evaluator"
        assert task_extension["target_identity_verified"] is False
        assert task_extension["report_origin"] == "rooflineos_task_evaluator"
        assert task_extension["report_origin_verified"] is False
        assert task_extension["operator_supplied_report"] is False
        assert task_extension["model_id"] == "test-model"
        assert task_extension["wall_time_scope"] == "bounded_runtime_evaluation_plus_report_validation"
        assert task_extension["operator_report"]["report_origin"] == "rooflineos_task_evaluator"
        assert task_extension["operator_report"]["report_origin_verified"] is False
        assert all(item.get("output_sha256") for item in task_extension["operator_report"]["results"])
        latency = next(item for item in run["observations"] if item["metric"] == "evaluator_client_round_trip_p95")
        assert latency["availability"] == "available" and latency["evidence_class"] == "measured"
        summary = run["extensions"]["rooflineos"]["operator_report"]["latency_summary"]
        assert summary["sample_count"] == 2 and summary["case_count"] == 2
        assert summary["evidence_class"] == "measured" and summary["p95_ms"] == latency["value"]
        assert "target-internal TTFT/TPOT" in summary["scope"]
        assert run["observations"][0]["value"] == 1.0
        assert run["observations"][0]["evidence_class"] == "operator_supplied"
        assert receipt["decision"] == "hold" and receipt["claims_allowed"] is False
        replay = client.post(path, json=request)
        assert replay.status_code == 200 and replay.json() == body
        assert len(requests) == 2, "idempotent retry must not call the runtime again"
        changed = {**request, "model_id": "other-model"}
        assert client.post(path, json=changed).status_code == 409
        fail_runtime = True
        failed_request = {**request, "idempotency_key": "task-suite-runtime-failure"}
        failed = client.post(path, json=failed_request)
        assert failed.status_code == 200, failed.text
        failed_run = failed.json()["experiment_run"]
        assert failed_run["status"] == "failed"
        assert failed_run["observations"][0]["value"] == 0.0
        assert all(item.get("error") for item in failed_run["extensions"]["rooflineos"]["operator_report"]["results"])
        assert failed.json()["decision_receipt"]["decision"] == "hold"
        assert failed.json()["decision_receipt"]["gate_status"] == "human_review_required"


def test_contract_plan_identity_pins_evidence_content(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router

    db_path = tmp_path / "plan-identity.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    payload = _contract_mission_payload()
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        first = client.post("/api/v1/mission/compile-contract", json=payload).json()
        same = client.post("/api/v1/mission/compile-contract", json=payload).json()
        payload["evidence_bundles"][0]["claims"][0]["disproof_test"] += " Additional falsification detail."
        changed = client.post("/api/v1/mission/compile-contract", json=payload).json()
    assert first["id"] == same["id"]
    assert first["id"] != changed["id"]


def test_contract_compile_persists_immutable_records_and_parent_links(tmp_path, monkeypatch):
    import io
    import zipfile
    from app.db import init_db, platform_contract_records, platform_contracts_by_parent
    from app.routers import mission as mission_router
    from app.services.platform_contracts import validate_contract

    db_path = tmp_path / "contract-flow.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    make_token = _configure_signed_identity(monkeypatch)
    token = make_token()
    other_token = make_token(tenant_id="tenant:other", sub="user:other")
    compile_only_token = make_token(scopes=["mission:compile"])
    payload = _contract_mission_payload()
    with TestClient(app) as anonymous:
        assert anonymous.post("/api/v1/mission/compile-contract", json=payload).status_code == 401
        assert anonymous.get("/api/v1/mission/contracts/unknown").status_code == 401
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        compiled = client.post("/api/v1/mission/compile-contract", json=payload)
        assert compiled.status_code == 200, compiled.text
        plan = compiled.json()
        with TestClient(app, headers={"Authorization": f"Bearer {compile_only_token}"}) as compile_only:
            assert compile_only.get(
                f"/api/v1/mission/contracts/{plan['id']}/export-review-bundle"
            ).status_code == 403
        with TestClient(app, headers={"Authorization": f"Bearer {other_token}"}) as other:
            assert other.get(f"/api/v1/mission/contracts/{plan['id']}").status_code == 404
            assert other.get(f"/api/v1/mission/contracts/{plan['id']}/export-review-bundle").status_code == 404
            assert other.post(
                f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
                json={"candidate_id": "candidate-not-in-plan", "idempotency_key": "cross-tenant"},
            ).status_code == 404
        recompiled = client.post("/api/v1/mission/compile-contract", json=payload)
        assert recompiled.status_code == 200
        assert recompiled.json() == plan
        assert len(client.get(f"/api/v1/mission/contracts/{plan['id']}").json()["versions"]) == 1
        package_path = f"/api/v1/mission/contracts/{plan['id']}/export-review-bundle"
        first_package = client.get(package_path)
        second_package = client.get(package_path)
        assert first_package.status_code == second_package.status_code == 200
        assert first_package.content == second_package.content
        assert first_package.headers["x-content-sha256"] == hashlib.sha256(first_package.content).hexdigest()
        with zipfile.ZipFile(io.BytesIO(first_package.content)) as archive:
            names = archive.namelist()
            assert names == sorted(names)
            assert "launch.sh" not in names
            manifest = json.loads(archive.read("package-manifest.json"))
            assert set(names) - {"package-manifest.json"} == set(manifest["contents_sha256"])
            for name, digest in manifest["contents_sha256"].items():
                assert hashlib.sha256(archive.read(name)).hexdigest() == digest
            assert manifest["lineage"]["mission_id"] == payload["mission_spec"]["id"]
            assert manifest["lineage"]["plan_id"] == plan["id"]
            assert manifest["authority"] == {
                "claims_allowed": False, "execution_authorized": False,
                "deployment_authorized": False, "production_writes_authorized": False,
            }
        rejected = client.post(
            f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
            json={"candidate_id": "candidate-not-in-plan", "idempotency_key": "invalid-candidate"},
        )
        assert rejected.status_code == 422
        assert platform_contracts_by_parent(plan["id"], "ExperimentRun", owner_tenant_id="tenant:integration-test", db_path=db_path) == []
        selected = next(candidate for candidate in plan["candidates"] if candidate["components"][0]["simulated_feasible"])
        verified = client.post(
            f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
            json={"candidate_id": selected["candidate_id"], "idempotency_key": "test-success-attempt-1"},
        )
        assert verified.status_code == 200, verified.text
        replayed = client.post(
            f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
            json={"candidate_id": selected["candidate_id"], "idempotency_key": "test-success-attempt-1"},
        )
        assert replayed.status_code == 200
        assert replayed.json() == verified.json()
        different_candidate = next(item for item in plan["candidates"] if item["candidate_id"] != selected["candidate_id"] and item["components"][0]["simulated_feasible"])
        conflict = client.post(
            f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
            json={"candidate_id": different_candidate["candidate_id"], "idempotency_key": "test-success-attempt-1"},
        )
        assert conflict.status_code == 409
        second_attempt = client.post(
            f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
            json={"candidate_id": selected["candidate_id"], "idempotency_key": "test-success-attempt-2"},
        )
        assert second_attempt.status_code == 200
        assert second_attempt.json()["experiment_run"]["attempt"] == 2
        run = verified.json()["experiment_run"]
        receipt = verified.json()["decision_receipt"]
        execution = verified.json()["execution_plan"]
        validate_contract(run)
        validate_contract(receipt)
        validate_contract(execution)
        plan_history = client.get(f"/api/v1/mission/contracts/{plan['id']}")
        mission_history = client.get(f"/api/v1/mission/contracts/{payload['mission_spec']['id']}")
        evidence_history = client.get(f"/api/v1/mission/contracts/{payload['evidence_bundles'][0]['id']}")
        run_history = client.get(f"/api/v1/mission/contracts/{run['id']}")
        receipt_history = client.get(f"/api/v1/mission/contracts/{receipt['id']}")
        execution_history = client.get(f"/api/v1/mission/contracts/{execution['id']}")

    assert plan_history.status_code == mission_history.status_code == evidence_history.status_code == 200
    assert run_history.status_code == receipt_history.status_code == execution_history.status_code == 200
    assert plan_history.json()["latest"]["contract"] == plan
    assert mission_history.json()["latest"]["parent_ids"] == [payload["evidence_bundles"][0]["id"]]
    assert plan_history.json()["latest"]["parent_ids"] == [payload["evidence_bundles"][0]["id"], payload["mission_spec"]["id"]]
    assert evidence_history.json()["latest"]["contract"] == payload["evidence_bundles"][0]
    assert run["environment"]["mode"] == "in_process_proxy"
    assert verified.json()["telemetry_mode"] == "in_process_mock_router"
    assert execution["scope"] == "sandbox_experiment"
    assert execution["approval_required"] is True and execution["execution_authorized"] is False
    assert {budget["resource"]: budget["value"] for budget in execution["budgets"]}["requests"] == 304
    execution_sha = hashlib.sha256(json.dumps(execution, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    run_ext = run["extensions"]["rooflineos"]
    assert run_ext["execution_plan_ref"] == execution["id"]
    assert run_ext["execution_plan_sha256"] == execution_sha
    assert run_ext["actual_resource_use"]["requests"] <= 304
    assert run_ext["actual_resource_use"]["provider_calls"] == run_ext["actual_resource_use"]["external_writes"] == 0
    assert execution_history.json()["latest"]["contract"] == execution
    assert platform_contract_records(execution["id"], owner_tenant_id="tenant:integration-test", db_path=db_path)
    observed = {observation["metric"]: observation for observation in run["observations"]}
    assert {item["evidence_class"] for item in observed.values() if item["availability"] == "available"} == {"in_process"}
    assert {metric for metric, item in observed.items() if item["availability"] == "unavailable"} == {
        "task_quality", "ttft", "tpot", "target_hardware_telemetry"
    }
    assert all(observed[metric]["value"] is None and observed[metric]["evidence_class"] == "unavailable" for metric in ("task_quality", "ttft", "tpot", "target_hardware_telemetry"))
    assert "does not execute the declared user task" in observed["task_quality"]["unavailable_reason"]
    assert receipt["decision"] == "hold"
    assert receipt["gate_status"] == "incomplete"
    assert receipt["claims_allowed"] is False


def test_persisted_contract_records_are_tenant_scoped(tmp_path, monkeypatch):
    from app.db import init_db, platform_contract_records
    from app.routers import mission as mission_router

    db_path = tmp_path / "tenant-contract-flow.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    make_token = _configure_signed_identity(monkeypatch)
    tenant_a = make_token()
    tenant_b = make_token(tenant_id="tenant:other", sub="user:other-operator")
    payload = _contract_mission_payload()
    with TestClient(app, headers={"Authorization": f"Bearer {tenant_a}"}) as client_a:
        compiled_a = client_a.post("/api/v1/mission/compile-contract", json=payload)
        assert compiled_a.status_code == 200
        plan_a = compiled_a.json()
        plan_path = f"/api/v1/mission/contracts/{plan_a['id']}"
        assert client_a.get(plan_path).status_code == 200
    with TestClient(app, headers={"Authorization": f"Bearer {tenant_b}"}) as client_b:
        assert client_b.get(plan_path).status_code == 404
        compiled_b = client_b.post("/api/v1/mission/compile-contract", json=payload)
        assert compiled_b.status_code == 200
        assert compiled_b.json()["id"] == plan_a["id"]
        history_b = client_b.get(plan_path)
        assert history_b.status_code == 200
    a_records = platform_contract_records(plan_a["id"], owner_tenant_id="tenant:integration-test", db_path=db_path)
    b_records = platform_contract_records(plan_a["id"], owner_tenant_id="tenant:other", db_path=db_path)
    assert len(a_records) == len(b_records) == 1
    assert a_records[0]["record_digest"] != b_records[0]["record_digest"]


def test_in_process_timeout_is_saved_as_failed_run_and_hold_receipt(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router

    async def timeout(*args, **kwargs):
        raise TimeoutError("synthetic test timeout")

    db_path = tmp_path / "failed-contract-flow.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    monkeypatch.setattr(mission_router, "_run_in_process_benchmark", timeout)
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        compiled = client.post("/api/v1/mission/compile-contract", json=_contract_mission_payload())
        assert compiled.status_code == 200, compiled.text
        plan = compiled.json()
        feasible = next(item for item in plan["candidates"] if item["components"][0]["simulated_feasible"])
        verified = client.post(
            f"/api/v1/mission/contracts/{plan['id']}/verify-in-process",
            json={"candidate_id": feasible["candidate_id"], "idempotency_key": "test-timeout-attempt-1"},
        )
    assert verified.status_code == 200, verified.text
    body = verified.json()
    assert body["experiment_run"]["status"] == "failed"
    assert body["execution_plan"]["execution_authorized"] is False
    assert body["experiment_run"]["extensions"]["rooflineos"]["execution_plan_ref"] == body["execution_plan"]["id"]
    unavailable = {item["metric"]: item for item in body["experiment_run"]["observations"]}
    assert unavailable["task_quality"]["availability"] == "unavailable"
    assert unavailable["target_hardware_telemetry"]["availability"] == "unavailable"
    assert body["decision_receipt"]["gate_status"] == "failed"
    assert "10-second wall-time budget" in body["decision_receipt"]["rationale"]


def test_contract_mission_compile_rejects_unresolved_evidence_and_unreviewed_sandbox(monkeypatch):
    payload = _contract_mission_payload()
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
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


def test_contract_mission_compile_rejects_unsupported_family_and_hardware(monkeypatch):
    payload = _contract_mission_payload()
    token = _configure_signed_identity(monkeypatch)()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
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


def test_review_bundle_browser_cookie_is_narrow_production_read_exception(tmp_path, monkeypatch):
    from app.db import init_db
    from app.routers import mission as mission_router

    db_path = tmp_path / "review-cookie.sqlite"
    init_db(db_path)
    monkeypatch.setattr(mission_router, "DB_PATH", db_path)
    make_token = _configure_signed_identity(monkeypatch)
    token = make_token()
    wrong_scope_token = make_token(scopes=["task-eval:run"])
    other_tenant_token = make_token(tenant_id="tenant:other", sub="user:other")
    payload = _contract_mission_payload()
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
        compiled = client.post("/api/v1/mission/compile-contract", json=payload)
        assert compiled.status_code == 200, compiled.text
        plan = compiled.json()

    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    path = f"/api/v1/mission/contracts/{plan['id']}/export-review-bundle"
    with TestClient(app) as browser:
        assert browser.get(path).status_code == 401
        denied_scope = browser.get(path, cookies={"rooflineos_read_session": wrong_scope_token})
        assert denied_scope.status_code == 403
        hidden = browser.get(path, cookies={"rooflineos_read_session": other_tenant_token})
        assert hidden.status_code == 404
        exported = browser.get(path, cookies={"rooflineos_read_session": token})
        assert exported.status_code == 200
        assert exported.headers["cache-control"] == "private, no-store"
        assert exported.headers["cross-origin-resource-policy"] == "same-origin"
        # A signed bearer with mission:compile may append a non-executing plan in
        # production; the separate compile cookie path still requires CSRF.
        blocked_write = browser.post(
            "/api/v1/mission/compile-contract", json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert blocked_write.status_code == 200
        assert blocked_write.json()["selected_candidate_id"] is None
        assert blocked_write.json()["approval_required"] is True

