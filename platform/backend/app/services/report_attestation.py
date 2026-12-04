"""Optional RooflineOS service attestation for persisted task-evaluation reports."""
from __future__ import annotations

import os
import time

import jwt


class ReportAttestationConfigurationError(ValueError):
    """The report-signing configuration is incomplete or invalid."""


def sign_report_attestation(
    *, report_sha256: str, mission_ref: str, plan_ref: str, run_ref: str,
    candidate_id: str, report_origin: str,
) -> str | None:
    """Sign provenance claims for a canonical report; never claims target identity."""
    private_key = os.environ.get("ROOFLINEOS_REPORT_SIGNING_PRIVATE_KEY_PEM")
    key_id = os.environ.get("ROOFLINEOS_REPORT_SIGNING_KEY_ID")
    issuer = os.environ.get("ROOFLINEOS_REPORT_ISSUER")
    audience = os.environ.get("ROOFLINEOS_REPORT_AUDIENCE")
    values = (private_key, key_id, issuer, audience)
    if not any(values):
        return None
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ReportAttestationConfigurationError("RooflineOS report-signing configuration is incomplete")
    if len(key_id) > 128 or len(issuer) > 500 or len(audience) > 500:
        raise ReportAttestationConfigurationError("RooflineOS report-signing configuration exceeds bounds")
    claims = {
        "iss": issuer, "aud": audience, "sub": "service:rooflineos-task-evaluator",
        "iat": int(time.time()), "report_sha256": report_sha256,
        "mission_ref": mission_ref, "plan_ref": plan_ref, "run_ref": run_ref,
        "candidate_id": candidate_id, "report_origin": report_origin,
    }
    try:
        return jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": key_id})
    except (jwt.PyJWTError, TypeError, ValueError) as exc:
        raise ReportAttestationConfigurationError("RooflineOS report-signing key is invalid") from exc
