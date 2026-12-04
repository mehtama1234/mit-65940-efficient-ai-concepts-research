"""Fail-closed verification for signed platform access tokens."""
from __future__ import annotations

import os
import json
from dataclasses import dataclass

import jwt
from fastapi import HTTPException

from .jwks import JWKSConfigurationError, UnknownSigningKeyError, load_signing_key
from .service_policy import ServicePolicyError, effective_service_authority


@dataclass(frozen=True)
class Principal:
    subject: str
    tenant_id: str
    issuer: str
    audience: str
    roles: tuple[str, ...]
    scopes: tuple[str, ...]


def require_principal(
    authorization: str | None,
    required_scope: str,
    *,
    required_role: str | None = None,
    allow_production: bool = False,
) -> Principal:
    """Verify an RS256 token using an explicitly configured issuer, audience and key."""
    profile = os.environ.get("PLATFORM_ENVIRONMENT", "production").casefold()
    # Production remains disabled by default; a read-only route may opt in narrowly.
    if profile not in {"local", "test"} and not allow_production:
        raise HTTPException(503, "Task-evaluation writes are disabled outside explicit local or test profiles")
    if profile == "local" and os.environ.get("PLATFORM_AUTH_LOCAL_FIXTURE") == "true" and not authorization:
        return Principal(
            subject="local-fixture", tenant_id="local-fixture", issuer="local-only",
            audience="rooflineos-local", roles=(required_role or "operator",), scopes=(required_scope,),
        )
    issuer = os.environ.get("PLATFORM_AUTH_ISSUER")
    audience = os.environ.get("PLATFORM_AUTH_AUDIENCE")
    key_set_raw = os.environ.get("PLATFORM_AUTH_PUBLIC_KEYS_JSON")
    public_key = os.environ.get("PLATFORM_AUTH_PUBLIC_KEY_PEM")
    jwks_url = os.environ.get("PLATFORM_AUTH_JWKS_URL")
    configured_key_sources = sum(bool(value) for value in (key_set_raw, public_key, jwks_url))
    if configured_key_sources > 1:
        raise HTTPException(503, "Configure exactly one signed identity key source")
    key_set = None
    if key_set_raw:
        try:
            parsed = json.loads(key_set_raw)
        except (TypeError, ValueError) as exc:
            raise HTTPException(503, "Signed identity key set configuration is invalid") from exc
        if (
            not isinstance(parsed, dict) or not parsed
            or any(not isinstance(kid, str) or not kid.strip() or len(kid) > 128 for kid in parsed)
            or any(not isinstance(pem, str) or not pem.strip() for pem in parsed.values())
        ):
            raise HTTPException(503, "Signed identity key set configuration is invalid")
        key_set = parsed
    if not issuer or not audience or (key_set is None and not public_key and not jwks_url):
        raise HTTPException(503, "Signed identity verification is not configured; protected writes are disabled")

    scheme, separator, token = (authorization or "").partition(" ")
    if not separator or scheme.casefold() != "bearer" or not token.strip():
        raise HTTPException(401, "A valid signed bearer token is required")
    try:
        if jwks_url:
            token_header = jwt.get_unverified_header(token.strip())
            kid = token_header.get("kid")
            verify_key = load_signing_key(jwks_url, kid)
        elif key_set is not None:
            token_header = jwt.get_unverified_header(token.strip())
            kid = token_header.get("kid")
            if not isinstance(kid, str) or kid not in key_set:
                raise HTTPException(401, "Bearer token key ID is missing or unknown")
            verify_key = key_set[kid]
        else:
            # Backward-compatible static PEM mode. Rotation-aware deployments should
            # configure overlapping keys and require `kid` selection via the key set.
            verify_key = public_key
        claims = jwt.decode(
            token.strip(),
            verify_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["iss", "aud", "sub", "exp", "tenant_id", "scopes"]},
        )
    except UnknownSigningKeyError as exc:
        raise HTTPException(401, str(exc)) from exc
    except JWKSConfigurationError as exc:
        raise HTTPException(503, "JWKS signing key verification is unavailable or misconfigured") from exc
    except (jwt.PyJWTError, TypeError, ValueError) as exc:
        raise HTTPException(401, "Bearer token signature or required claims are invalid") from exc

    subject, tenant_id = claims.get("sub"), claims.get("tenant_id")
    scopes, roles = claims.get("scopes"), claims.get("roles", [])
    if (
        not isinstance(subject, str) or not subject.strip() or len(subject) > 200
        or not isinstance(tenant_id, str) or not tenant_id.strip() or len(tenant_id) > 200
        or not isinstance(scopes, list) or any(not isinstance(value, str) for value in scopes)
        or not isinstance(roles, list) or any(not isinstance(value, str) for value in roles)
    ):
        raise HTTPException(401, "Bearer token identity or authorization claims are invalid")
    try:
        roles, scopes = effective_service_authority(subject, roles, scopes)
    except ServicePolicyError as exc:
        raise HTTPException(exc.status_code, str(exc)) from exc
    if required_scope not in scopes:
        raise HTTPException(403, f"Required scope is missing: {required_scope}")
    if required_role is not None and required_role not in roles:
        raise HTTPException(403, f"Required role is missing: {required_role}")
    return Principal(
        subject=subject,
        tenant_id=tenant_id,
        issuer=issuer,
        audience=audience,
        roles=tuple(sorted(set(roles))),
        scopes=tuple(sorted(set(scopes))),
    )
