"""Tests for the SQLite Audit Ledger API, Run Diffing, CSV Export, SPA serving, and roofline-cli."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.cli import main as cli_main
from app.main import app


def test_ledger_runs_diff_and_csv_export():
    with TestClient(app) as client:
        # Create two distinct mission compiler runs to diff
        r1 = client.post(
            "/api/v1/mission/compile",
            json={
                "name": "Ledger Run A (H100)",
                "modality": "llm",
                "model_params_b": 70.0,
                "hardware_id": "h100_sxm_80gb",
                "num_devices": 8,
            },
        )
        assert r1.status_code == 200
        id_a = r1.json()["run_id"]

        r2 = client.post(
            "/api/v1/mission/compile",
            json={
                "name": "Ledger Run B (RTX 5090 Visual)",
                "modality": "visual_diffusion",
                "model_params_b": 12.0,
                "hardware_id": "rtx_5090_32gb",
                "num_devices": 1,
            },
        )
        assert r2.status_code == 200
        id_b = r2.json()["run_id"]

        # List runs with module filter
        listed = client.get("/api/v1/ledger/runs?module=mission_compiler&limit=10")
        assert listed.status_code == 200
        ldata = listed.json()
        assert ldata["telemetry_mode"] == "sqlite_audit_ledger"
        assert ldata["claims_allowed"] is False
        assert ldata["stats"]["total_runs"] >= 2
        run_ids = {r["id"] for r in ldata["runs"]}
        assert {id_a, id_b} <= run_ids

        # Diff the two runs
        diff = client.get(f"/api/v1/ledger/diff?run_a={id_a}&run_b={id_b}")
        assert diff.status_code == 200
        ddata = diff.json()
        assert ddata["run_a"]["id"] == id_a
        assert ddata["run_b"]["id"] == id_b
        assert ddata["changed_count"] >= 1
        assert any(d["metric"] == "stages" for d in ddata["deltas"])

        # Export CSV
        csv_resp = client.get("/api/v1/ledger/export.csv?limit=10")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers["content-type"]
        assert "id,created_at,module,hardware_id,passed_kill_criteria,summary_json" in csv_resp.text


def test_roofline_cli_end_to_end(tmp_path: Path, capsys):
    # 1. presets
    assert cli_main(["presets", "--json"]) == 0
    out_pre = json.loads(capsys.readouterr().out)
    assert len(out_pre["presets"]) == 4

    # 2. compile
    assert cli_main(["compile", "--preset", "enterprise_coding_agent_70b", "--json"]) == 0
    out_comp = json.loads(capsys.readouterr().out)
    assert out_comp["verdict"] == "SIMULATED_FEASIBLE"

    # 3. compare
    assert cli_main(["compare", "--modality", "llm", "--model-b", "70", "--devices", "8", "--json"]) == 0
    out_cmp = json.loads(capsys.readouterr().out)
    assert len(out_cmp["candidates"]) >= 4

    # 4. export-bundle
    bundle_path = tmp_path / "cli-bundle.zip"
    assert cli_main(["export-bundle", "--preset", "local_4k_video_studio", "--out", str(bundle_path), "--json"]) == 0
    capsys.readouterr()
    assert bundle_path.is_file()
    with zipfile.ZipFile(bundle_path) as zf:
        assert {"roofline-router.yaml", "launch.sh", "quant-recipe.json", "ADR.md", "README-DEPLOY.md"} <= set(zf.namelist())
        bundle_readme = zf.read("README-DEPLOY.md").decode("utf-8")
        assert "Deployment Authorization:** not granted" in bundle_readme
        assert "not been validated on the named target" in bundle_readme
        assert "## Quickstart" not in bundle_readme

    # 5. verify-live
    assert cli_main(["verify-live", "--preset", "enterprise_coding_agent_70b", "--json"]) == 0
    out_ver = json.loads(capsys.readouterr().out)
    assert out_ver["verified"] is True
    assert out_ver["speculation_toggles"] >= 1

    # 6. ledger
    assert cli_main(["ledger", "--limit", "5", "--json"]) == 0
    out_led = json.loads(capsys.readouterr().out)
    assert out_led["stats"]["total_runs"] >= 2


def test_frontier_signal_bridge():
    with TestClient(app) as client:
        r = client.get("/api/v1/knowledge/frontier-signals")
        assert r.status_code == 200
        body = r.json()
        assert body["claims_allowed"] is False
        assert body["theme_id"] == "efficient_ai_systems_and_hardware_codesign"
        assert body["count"] >= 4
        assert len(body["theme_ids"]) >= 3
        allowed_limits = {"information", "waiting_or_movement", "feedback_or_delay", "sample_support", "boundary_constraint", "incentive_or_proxy_gap"}
        for s in body["signals"]:
            assert s["slug"]
            assert s["claims_allowed"] is False
            assert s["fundamental_limit"] in allowed_limits
            assert len(s["source_sha256"]) == 64
            assert s["disproof_test"]
            assert s["recommended_preset_id"] is None or s["recommended_preset_id"] in {"enterprise_coding_agent_70b", "local_4k_video_studio", "robotics_drone_mcu_256kb", "clinical_qlora_32b_single_gpu"}
        assert set(body["unresolved_slugs"]) == {s["slug"] for s in body["signals"] if s["recommended_preset_id"] is None}

