#!/usr/bin/env python3
"""Turnkey operator CLI for External Gate 2: Production OIDC / JWKS Readiness.

Fails closed whenever production OIDC/JWKS environment variables or CORS controls
are missing or unsafe. Never fabricates OIDC tokens or mocks an external IdP.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

GATE_ID = "external_oidc_jwks"
MAX_URL_LENGTH = 2048
MAX_JWKS_BYTES = 64 * 1024
MAX_JWKS_KEYS = 32
PRIVATE_JWK_FIELDS = frozenset({"d", "p", "q", "dp", "dq", "qi", "oth"})

REQUIRED_ENV_VARS = (
    "PLATFORM_ENVIRONMENT",
    "PLATFORM_AUTH_LOCAL_FIXTURE",
    "PLATFORM_AUTH_ISSUER",
    "PLATFORM_AUTH_JWKS_URL",
    "PLATFORM_AUTH_AUDIENCE",
    "ROOFLINE_CORS_ORIGINS",
)


def _validate_https_url(value: str, label: str) -> str | None:
    """Validate a bounded HTTPS URL matching RooflineOS jwks._validate_url rules."""
    try:
        parsed = urlsplit(value)
    except ValueError:
        return f"{label} is not a valid URL"
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.fragment
        or len(value) > MAX_URL_LENGTH
    ):
        return (
            f"{label} must be a bounded HTTPS URL without embedded credentials or fragment"
        )
    return None


def _validate_cors_origins(raw: str) -> tuple[bool, list[str], list[str]]:
    """Validate explicit non-wildcard CORS origins."""
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    errors: list[str] = []
    if not origins:
        errors.append("ROOFLINE_CORS_ORIGINS must declare at least one explicit origin")
        return False, [], errors
    for origin in origins:
        if origin == "*" or "*" in origin:
            errors.append(
                "ROOFLINE_CORS_ORIGINS must not contain wildcard '*' in production"
            )
            continue
        parsed = urlsplit(origin)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            errors.append(f"ROOFLINE_CORS_ORIGINS contains invalid origin: {origin}")
    return len(errors) == 0, origins, errors


def validate_jwks_document(document: Any) -> dict[str, Any]:
    """Validate a JWKS JSON object structure (`keys` array with `kid`, `kty`, `alg`)."""
    errors: list[str] = []
    kids: list[str] = []
    rs256_kids: list[str] = []

    if not isinstance(document, dict):
        return {
            "valid": False,
            "key_count": 0,
            "kids": [],
            "rs256_kids": [],
            "errors": ["JWKS document must be a JSON object"],
        }

    entries = document.get("keys")
    if not isinstance(entries, list) or not entries:
        return {
            "valid": False,
            "key_count": 0,
            "kids": [],
            "rs256_kids": [],
            "errors": ["JWKS document must contain a non-empty 'keys' array"],
        }
    if len(entries) > MAX_JWKS_KEYS:
        errors.append(f"JWKS document must contain at most {MAX_JWKS_KEYS} keys")

    seen_kids: set[str] = set()
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"JWKS keys[{idx}] must be a JSON object")
            continue

        kid = entry.get("kid")
        kty = entry.get("kty")
        alg = entry.get("alg")

        if not isinstance(kid, str) or not kid.strip() or len(kid) > 128:
            errors.append(f"JWKS keys[{idx}] missing valid non-empty string 'kid'")
        elif kid in seen_kids:
            errors.append(f"JWKS keys[{idx}] has duplicate 'kid': {kid}")
        else:
            seen_kids.add(kid)
            kids.append(kid)

        if not isinstance(kty, str) or not kty.strip():
            errors.append(f"JWKS keys[{idx}] missing valid non-empty string 'kty'")

        if not isinstance(alg, str) or not alg.strip():
            errors.append(f"JWKS keys[{idx}] missing valid non-empty string 'alg'")

        leaked_private = sorted(PRIVATE_JWK_FIELDS.intersection(entry.keys()))
        if leaked_private:
            errors.append(
                f"JWKS keys[{idx}] contains private key fields ({', '.join(leaked_private)}); public keys only"
            )

        if (
            isinstance(kid, str)
            and kid.strip()
            and kty == "RSA"
            and alg == "RS256"
            and entry.get("use", "sig") == "sig"
        ):
            rs256_kids.append(kid)

    if not rs256_kids:
        errors.append(
            "JWKS document must contain at least one RSA RS256 signing key for RooflineOS"
        )

    return {
        "valid": len(errors) == 0,
        "key_count": len(entries),
        "kids": kids,
        "rs256_kids": rs256_kids,
        "errors": errors,
    }


def validate_jwks_file(path: str | Path) -> dict[str, Any]:
    """Read and validate a bounded JWKS JSON file from disk."""
    target = Path(path)
    if not target.is_file():
        return {
            "valid": False,
            "path": str(target),
            "key_count": 0,
            "kids": [],
            "rs256_kids": [],
            "errors": [f"JWKS file not found: {target}"],
        }
    raw_bytes = target.read_bytes()
    if len(raw_bytes) > MAX_JWKS_BYTES:
        return {
            "valid": False,
            "path": str(target),
            "key_count": 0,
            "kids": [],
            "rs256_kids": [],
            "errors": [f"JWKS file exceeds {MAX_JWKS_BYTES} byte limit"],
        }
    try:
        document = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        return {
            "valid": False,
            "path": str(target),
            "key_count": 0,
            "kids": [],
            "rs256_kids": [],
            "errors": [f"JWKS file is not valid UTF-8 JSON: {exc}"],
        }
    result = validate_jwks_document(document)
    result["path"] = str(target)
    return result


def evaluate_oidc_readiness(
    env: Mapping[str, str] | None = None,
    *,
    jwks_path: str | Path | None = None,
) -> dict[str, Any]:
    """Evaluate External Gate 2 readiness without fabricating tokens or leaking secrets."""
    source = os.environ if env is None else env

    missing: list[str] = []
    errors: list[str] = []

    def _get(name: str) -> str:
        return (source.get(name) or "").strip()

    for var in REQUIRED_ENV_VARS:
        if not _get(var):
            missing.append(var)

    platform_env = _get("PLATFORM_ENVIRONMENT")
    if platform_env and platform_env.casefold() != "production":
        errors.append("PLATFORM_ENVIRONMENT must be 'production'")

    local_fixture = _get("PLATFORM_AUTH_LOCAL_FIXTURE")
    if local_fixture and local_fixture.casefold() != "false":
        errors.append("PLATFORM_AUTH_LOCAL_FIXTURE must be 'false' in production")

    issuer = _get("PLATFORM_AUTH_ISSUER")
    if issuer:
        issuer_err = _validate_https_url(issuer, "PLATFORM_AUTH_ISSUER")
        if issuer_err:
            errors.append(issuer_err)

    jwks_url = _get("PLATFORM_AUTH_JWKS_URL")
    if jwks_url:
        jwks_url_err = _validate_https_url(jwks_url, "PLATFORM_AUTH_JWKS_URL")
        if jwks_url_err:
            errors.append(jwks_url_err)

    # RooflineOS identity.py enforces exactly one signing key source.
    static_sources = [
        name
        for name in ("PLATFORM_AUTH_PUBLIC_KEY_PEM", "PLATFORM_AUTH_PUBLIC_KEYS_JSON")
        if _get(name)
    ]
    if jwks_url and static_sources:
        errors.append(
            "Configure exactly one signing key source; unset "
            + ", ".join(static_sources)
            + " when PLATFORM_AUTH_JWKS_URL is set"
        )

    cors_raw = _get("ROOFLINE_CORS_ORIGINS")
    cors_ok = False
    cors_origins: list[str] = []
    if cors_raw:
        cors_ok, cors_origins, cors_errors = _validate_cors_origins(cors_raw)
        errors.extend(cors_errors)

    cache_raw = _get("PLATFORM_AUTH_JWKS_CACHE_SECONDS")
    if cache_raw:
        try:
            ttl = int(cache_raw)
        except ValueError:
            errors.append("PLATFORM_AUTH_JWKS_CACHE_SECONDS must be an integer")
        else:
            if not 30 <= ttl <= 3600:
                errors.append(
                    "PLATFORM_AUTH_JWKS_CACHE_SECONDS must be between 30 and 3600"
                )

    jwks_result: dict[str, Any] | None = None
    if jwks_path is not None:
        jwks_result = validate_jwks_file(jwks_path)
        if not jwks_result["valid"]:
            errors.extend(jwks_result["errors"])

    passed = len(missing) == 0 and len(errors) == 0
    payload: dict[str, Any] = {
        "gate": GATE_ID,
        "status": "READY" if passed else "HOLD",
        "missing": missing,
        "errors": errors,
        "checks": {
            "platform_environment_production": platform_env.casefold() == "production",
            "local_fixture_disabled": local_fixture.casefold() == "false",
            "oidc_issuer_https": bool(issuer)
            and _validate_https_url(issuer, "PLATFORM_AUTH_ISSUER") is None,
            "oidc_jwks_url_https": bool(jwks_url)
            and _validate_https_url(jwks_url, "PLATFORM_AUTH_JWKS_URL") is None,
            "oidc_audience_set": bool(_get("PLATFORM_AUTH_AUDIENCE")),
            "single_signing_key_source": not (bool(jwks_url) and bool(static_sources)),
            "cors_explicit_non_wildcard": cors_ok,
        },
        "cors_origin_count": len(cors_origins),
        # Readiness audit validates configuration & JWKS structure only;
        # live token claims still require external IdP verification at runtime.
        "claims_allowed": False,
    }
    if jwks_result is not None:
        payload["jwks"] = jwks_result
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify RooflineOS External Gate 2 (Production OIDC/JWKS) readiness."
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Emit JSON readiness report and exit 0 even when status is HOLD.",
    )
    parser.add_argument(
        "--verify-jwks-json",
        metavar="PATH",
        help="Path to a JWKS JSON document to validate (keys array with kid, kty, alg).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = evaluate_oidc_readiness(jwks_path=args.verify_jwks_json)
    print(json.dumps(report, indent=2, sort_keys=True))
    if report["status"] == "READY" or args.check_only:
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
