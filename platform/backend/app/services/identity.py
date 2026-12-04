"""Fail-closed verification for signed platform access tokens."""
from __future__ import annotations

import os
from dataclasses import dataclass

import jwt
from fastapi import HTTPException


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
) -> Principal:
    """Verify an RS256 token using an explicitly configured issuer, audience and key."""
    profile = os.environ.get("PLATFORM_ENVIRONMENT", "production").casefold()
    if profile not in {"local", "test"}:
        raise HTTPException(503, "Task-evaluation writes are disabled outside explicit local or test profiles")
    issuer = os.environ.get("PLATFORM_AUTH_ISSUER")
    audience = os.environ.get("PLATFORM_AUTH_AUDIENCE")
    public_key = os.environ.get("PLATFORM_AUTH_PUBLIC_KEY_PEM")
    if not issuer or not audience or not public_key:
        raise HTTPException(503, "Signed identity verification is not configured; protected writes are disabled")

    scheme, separator, token = (authorization or "").partition(" ")
    if not separator or scheme.casefold() != "bearer" or not token.strip():
        raise HTTPException(401, "A valid signed bearer token is required")
    try:
        claims = jwt.decode(
            token.strip(),
            public_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["iss", "aud", "sub", "exp", "tenant_id", "scopes"]},
        )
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
