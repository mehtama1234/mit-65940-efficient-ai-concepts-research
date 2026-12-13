"""Tests for External Gate 2 (Production OIDC / JWKS) readiness kit."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

DEPLOY_DIR = Path(__file__).resolve().parents[2] / "deploy"
VERIFY_SCRIPT = DEPLOY_DIR / "verify_oidc_readiness.py"
ENV_EXAMPLE = DEPLOY_DIR / ".env.production.example"


def _load_verifier():
    spec = importlib.util.spec_from_file_location("verify_oidc_readiness", VERIFY_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _valid_prod_env() -> dict[str, str]:
    return {
        "PLATFORM_ENVIRONMENT": "production",
        "PLATFORM_AUTH_LOCAL_FIXTURE": "false",
        "PLATFORM_AUTH_ISSUER": "https://idp.corp.org",
        "PLATFORM_AUTH_JWKS_URL": "https://idp.corp.org/.well-known/jwks.json",
        "PLATFORM_AUTH_AUDIENCE": "rooflineos-prod",
        "ROOFLINE_CORS_ORIGINS": "https://studio.corp.org,https://ops.corp.org",
        "ROOFLINE_RATE_LIMIT_RPM": "120",
        "ROOFLINE_ADMIN_TOKEN": "operator-secret-must-not-appear-in-output",
    }


def _valid_jwks_doc() -> dict[str, object]:
    return {
        "keys": [
            {
                "kid": "prod-rsa-2026-q4",
                "kty": "RSA",
                "alg": "RS256",
                "use": "sig",
                "n": "sXchDaQebSXKcvLx2l6d0",
                "e": "AQAB",
            }
        ]
    }


def test_missing_env_fails_closed_hold_and_exit_codes():
    mod = _load_verifier()
    report = mod.evaluate_oidc_readiness(env={})
    assert report["gate"] == "external_oidc_jwks"
    assert report["status"] == "HOLD"
    assert report["claims_allowed"] is False
    assert set(report["missing"]) == {
        "PLATFORM_ENVIRONMENT",
        "PLATFORM_AUTH_LOCAL_FIXTURE",
        "PLATFORM_AUTH_ISSUER",
        "PLATFORM_AUTH_JWKS_URL",
        "PLATFORM_AUTH_AUDIENCE",
        "ROOFLINE_CORS_ORIGINS",
    }

    # CLI exits 2 by default when env vars are missing
    proc_fail = subprocess.run(
        [sys.executable, str(VERIFY_SCRIPT)],
        env={},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_fail.returncode == 2
    parsed_fail = json.loads(proc_fail.stdout)
    assert parsed_fail["gate"] == "external_oidc_jwks"
    assert parsed_fail["status"] == "HOLD"
    assert parsed_fail["claims_allowed"] is False

    # CLI exits 0 with --check-only while still reporting HOLD
    proc_check = subprocess.run(
        [sys.executable, str(VERIFY_SCRIPT), "--check-only"],
        env={},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_check.returncode == 0
    parsed_check = json.loads(proc_check.stdout)
    assert parsed_check["status"] == "HOLD"
    assert parsed_check["claims_allowed"] is False


def test_wildcard_cors_and_insecure_oidc_rejected():
    mod = _load_verifier()

    for bad_cors in ("*", "https://studio.corp.org,*", "https://*.corp.org"):
        env = _valid_prod_env()
        env["ROOFLINE_CORS_ORIGINS"] = bad_cors
        report = mod.evaluate_oidc_readiness(env=env)
        assert report["status"] == "HOLD"
        assert report["checks"]["cors_explicit_non_wildcard"] is False
        assert any("wildcard" in err.lower() for err in report["errors"])

    # Non-HTTPS OIDC issuer and JWKS URL must be rejected
    env_http = _valid_prod_env()
    env_http["PLATFORM_AUTH_ISSUER"] = "http://idp.corp.org"
    env_http["PLATFORM_AUTH_JWKS_URL"] = "http://idp.corp.org/.well-known/jwks.json"
    report_http = mod.evaluate_oidc_readiness(env=env_http)
    assert report_http["status"] == "HOLD"
    assert report_http["checks"]["oidc_issuer_https"] is False
    assert report_http["checks"]["oidc_jwks_url_https"] is False

    # Local fixture enabled or non-production profile must be rejected
    env_local = _valid_prod_env()
    env_local["PLATFORM_ENVIRONMENT"] = "local"
    env_local["PLATFORM_AUTH_LOCAL_FIXTURE"] = "true"
    report_local = mod.evaluate_oidc_readiness(env=env_local)
    assert report_local["status"] == "HOLD"
    assert report_local["checks"]["platform_environment_production"] is False
    assert report_local["checks"]["local_fixture_disabled"] is False

    # Multiple signing key sources must be rejected to match identity.py
    env_multi = _valid_prod_env()
    env_multi["PLATFORM_AUTH_PUBLIC_KEY_PEM"] = "-----BEGIN PUBLIC KEY-----\n..."
    report_multi = mod.evaluate_oidc_readiness(env=env_multi)
    assert report_multi["status"] == "HOLD"
    assert report_multi["checks"]["single_signing_key_source"] is False


def test_valid_production_env_and_jwks_json_validation(tmp_path: Path):
    jwks_file = tmp_path / "jwks.json"
    jwks_file.write_text(json.dumps(_valid_jwks_doc()), encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(VERIFY_SCRIPT), "--verify-jwks-json", str(jwks_file)],
        env=_valid_prod_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    report = json.loads(proc.stdout)
    assert report["gate"] == "external_oidc_jwks"
    assert report["status"] == "READY"
    assert report["missing"] == []
    assert report["errors"] == []
    assert report["claims_allowed"] is False
    assert report["jwks"]["valid"] is True
    assert report["jwks"]["kids"] == ["prod-rsa-2026-q4"]
    assert report["jwks"]["rs256_kids"] == ["prod-rsa-2026-q4"]
    # Secrets must never leak into report output
    assert "operator-secret-must-not-appear-in-output" not in proc.stdout


def test_invalid_jwks_documents_fail_closed(tmp_path: Path):
    mod = _load_verifier()

    # Missing required fields (kid, kty, alg)
    bad_fields = tmp_path / "bad_fields.json"
    bad_fields.write_text(json.dumps({"keys": [{"kty": "RSA"}]}), encoding="utf-8")
    r_fields = mod.evaluate_oidc_readiness(env=_valid_prod_env(), jwks_path=bad_fields)
    assert r_fields["status"] == "HOLD"
    assert r_fields["jwks"]["valid"] is False

    # Private key material must be rejected
    leaked_priv = tmp_path / "leaked_priv.json"
    leaked_priv.write_text(
        json.dumps(
            {
                "keys": [
                    {
                        "kid": "k1",
                        "kty": "RSA",
                        "alg": "RS256",
                        "d": "PRIVATE_EXPONENT",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    r_priv = mod.evaluate_oidc_readiness(env=_valid_prod_env(), jwks_path=leaked_priv)
    assert r_priv["status"] == "HOLD"
    assert any("private key" in err.lower() for err in r_priv["errors"])

    # Empty keys array rejected
    empty_keys = tmp_path / "empty_keys.json"
    empty_keys.write_text(json.dumps({"keys": []}), encoding="utf-8")
    r_empty = mod.evaluate_oidc_readiness(env=_valid_prod_env(), jwks_path=empty_keys)
    assert r_empty["status"] == "HOLD"


def test_env_production_example_documents_required_vars_safely():
    assert ENV_EXAMPLE.is_file()
    content = ENV_EXAMPLE.read_text(encoding="utf-8")
    required_snippets = (
        "PLATFORM_ENVIRONMENT=production",
        "PLATFORM_AUTH_LOCAL_FIXTURE=false",
        "PLATFORM_AUTH_ISSUER=https://",
        "PLATFORM_AUTH_JWKS_URL=https://",
        "PLATFORM_AUTH_AUDIENCE=",
        "ROOFLINE_CORS_ORIGINS=https://",
        "ROOFLINE_RATE_LIMIT_RPM=",
        "ROOFLINE_ADMIN_TOKEN=",
    )
    for snippet in required_snippets:
        assert snippet in content, f"Missing expected entry in .env.production.example: {snippet}"
    assert "ROOFLINE_CORS_ORIGINS=*" not in content
