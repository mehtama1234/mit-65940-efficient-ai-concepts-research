"""Tests for the Production Acceptance Preflight Engine, API router, SQLite logging, and CLI gate."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.cli import main as cli_main
from app.main import app
from app.services.production_preflight import SUPPORTED_FAMILIES, evaluate_production_preflight


def _prod_env() -> dict[str, str]:
    return {
        "PLATFORM_ENVIRONMENT": "production",
        "PLATFORM_AUTH_LOCAL_FIXTURE": "false",
        "PLATFORM_AUTH_ISSUER": "https://idp.corp.org",
        "PLATFORM_AUTH_AUDIENCE": "rooflineos-prod",
        "PLATFORM_AUTH_JWKS_URL": "https://idp.corp.org/.well-known/jwks.json",
        "ROOFLINEOS_REPORT_ISSUER": "https://reports.corp.org",
        "ROOFLINEOS_REPORT_SIGNING_KEY_PEM": "SUPER_SECRET_KEY_MUST_NEVER_LEAK",
        "ROOFLINEOS_SESSION_ORIGIN": "https://studio.corp.org",
        "ROOFLINEOS_COMPILE_CSRF_SECRET": "a" * 48,
        "ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS": "https://serving.corp.org",
    }


def test_preflight_blocks_local_sandbox_across_all_families():
    for family in SUPPORTED_FAMILIES:
        receipt = evaluate_production_preflight(family=family, env={})
        assert receipt["telemetry_mode"] == "environment_preflight_audit"
        assert receipt["claims_allowed"] is False
        assert receipt["execution_authorized"] is False
        assert receipt["overall_status"] == "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"
        assert receipt["failed_count"] >= 5
        assert len(receipt["receipt_sha256"]) == 64


def test_preflight_passes_when_all_external_controls_provisioned_without_leaking_secrets():
    env = _prod_env()
    serving = evaluate_production_preflight(
        family="serving",
        target_ref="https://serving.corp.org",
        workload_ref="trace:prod-coding-agent-sha256-12345678",
        operator_principal="user:alice@corp.org",
        reviewer_principal="user:bob@corp.org",
        rollback_ref="runbook:router-rollback-v1",
        env=env,
    )
    assert serving["overall_status"] == "READY_FOR_EXTERNAL_ACCEPTANCE_RUN"
    assert serving["failed_count"] == 0
    assert serving["claims_allowed"] is False
    assert serving["execution_authorized"] is False
    serialized = json.dumps(serving)
    assert "SUPER_SECRET_KEY_MUST_NEVER_LEAK" not in serialized
    assert ("a" * 48) not in serialized

    # Same operator and reviewer must be rejected
    same_actor = evaluate_production_preflight(
        family="serving",
        target_ref="https://serving.corp.org",
        workload_ref="trace:prod-coding-agent-sha256-12345678",
        operator_principal="user:alice@corp.org",
        reviewer_principal="user:alice@corp.org",
        rollback_ref="runbook:router-rollback-v1",
        env=env,
    )
    assert same_actor["overall_status"] == "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"
    assert any(c["id"] == "shared_independent_reviewer" and not c["passed"] for c in same_actor["checks"])

    # GGUF cannot pass precision source checkpoint check
    gguf_prec = evaluate_production_preflight(
        family="precision",
        artifact_ref="model-q4_0.gguf",
        workload_ref="calib:wikitext-sha256-1234",
        device_ref="h100-node-01",
        operator_principal="user:alice@corp.org",
        reviewer_principal="user:bob@corp.org",
        rollback_ref="runbook:quant-rollback-v1",
        env=env,
    )
    assert gguf_prec["overall_status"] == "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"
    assert any(c["id"] == "precision_source_checkpoint" and not c["passed"] for c in gguf_prec["checks"])


def test_preflight_api_and_cli_integration(capsys):
    with TestClient(app) as client:
        fams = client.get("/api/v1/preflight/families")
        assert fams.status_code == 200
        assert len(fams.json()["families"]) == 5

        resp = client.post("/api/v1/preflight/evaluate", json={"family": "edge"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["overall_status"] == "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"
        assert body["run_id"] >= 1
        assert body["claims_allowed"] is False

        bad = client.post("/api/v1/preflight/evaluate", json={"family": "unknown_family"})
        assert bad.status_code == 422

    # CLI exits 2 when blocked on local sandbox
    code = cli_main(["preflight", "--family", "serving", "--json"])
    assert code == 2
    out = json.loads(capsys.readouterr().out)
    assert out["overall_status"] == "BLOCKED_FOR_PRODUCTION_ACCEPTANCE"
    assert out["claims_allowed"] is False
