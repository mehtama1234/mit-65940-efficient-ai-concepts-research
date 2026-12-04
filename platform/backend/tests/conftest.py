from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from app.db import init_db


@pytest.fixture
def signed_auth(monkeypatch):
    init_db()
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    issuer, audience = "https://identity.ledger.test", "rooflineos-test"
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "test")
    monkeypatch.setenv("PLATFORM_AUTH_ISSUER", issuer)
    monkeypatch.setenv("PLATFORM_AUTH_AUDIENCE", audience)
    monkeypatch.setenv("PLATFORM_AUTH_PUBLIC_KEY_PEM", public_pem)
    monkeypatch.delenv("PLATFORM_AUTH_PUBLIC_KEYS_JSON", raising=False)
    monkeypatch.delenv("PLATFORM_AUTH_JWKS_URL", raising=False)

    def issue(*, subject="user:ledger-test", tenant="tenant:ledger-test", roles=None, scopes=None):
        claims = {
            "iss": issuer, "aud": audience, "sub": subject, "tenant_id": tenant,
            "roles": roles or ["operator"],
            "scopes": scopes or ["telemetry:calibrate", "ledger:read"],
            "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        }
        return {"Authorization": f"Bearer {jwt.encode(claims, private_pem, algorithm='RS256')}"}

    return issue
