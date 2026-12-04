import base64
import json
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app.services import jwks
from app.services.identity import require_principal


def _b64int(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _key_pair():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    numbers = private.public_key().public_numbers()
    public_jwk = {"kty": "RSA", "kid": "key-1", "use": "sig", "alg": "RS256",
                  "n": _b64int(numbers.n), "e": _b64int(numbers.e)}
    return private_pem, public_jwk


def _token(private_pem: str, kid: str = "key-1", *, subject="service:agentos-test", roles=None, scopes=None) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "iss": "https://identity.example", "aud": "rooflineos-test",
        "sub": subject, "tenant_id": "tenant:test",
        "roles": roles if roles is not None else ["operator"],
        "scopes": scopes if scopes is not None else ["mission:read"],
        "iat": now, "exp": now + timedelta(minutes=5),
    }, private_pem, algorithm="RS256", headers={"kid": kid})


def _configure(monkeypatch, transport):
    jwks.clear_cache_for_tests()
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "test")
    monkeypatch.setenv("PLATFORM_AUTH_ISSUER", "https://identity.example")
    monkeypatch.setenv("PLATFORM_AUTH_AUDIENCE", "rooflineos-test")
    monkeypatch.setenv("PLATFORM_AUTH_JWKS_URL", "https://identity.example/keys")
    monkeypatch.setenv("PLATFORM_AUTH_JWKS_CACHE_SECONDS", "300")
    monkeypatch.setenv("PLATFORM_AUTH_SERVICE_POLICIES_JSON", json.dumps({
        "service:agentos-test": {"roles": ["operator"], "scopes": ["mission:read"]},
    }))
    monkeypatch.delenv("PLATFORM_AUTH_PUBLIC_KEYS_JSON", raising=False)
    monkeypatch.delenv("PLATFORM_AUTH_PUBLIC_KEY_PEM", raising=False)
    original = httpx.Client

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original(*args, **kwargs)

    monkeypatch.setattr(jwks.httpx, "Client", client_factory)


def test_jwks_identity_verifies_audience_scoped_service_token(monkeypatch):
    private, public_jwk = _key_pair()
    calls = []

    def handler(request):
        calls.append(request.url)
        return httpx.Response(200, json={"keys": [public_jwk]})

    _configure(monkeypatch, httpx.MockTransport(handler))
    principal = require_principal(f"Bearer {_token(private)}", "mission:read", required_role="operator")
    assert principal.subject == "service:agentos-test"
    assert principal.tenant_id == "tenant:test"
    assert len(calls) == 1


def test_jwks_identity_rejects_unknown_key_without_refetching(monkeypatch):
    private, public_jwk = _key_pair()
    calls = []

    def handler(request):
        calls.append(request.url)
        return httpx.Response(200, json={"keys": [public_jwk]})

    _configure(monkeypatch, httpx.MockTransport(handler))
    require_principal(f"Bearer {_token(private)}", "mission:read", required_role="operator")
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {_token(private, 'unknown')}", "mission:read", required_role="operator")
    assert error.value.status_code == 401
    assert len(calls) == 1


def test_service_identity_authority_is_clamped_by_receiver_policy(monkeypatch):
    private, public_jwk = _key_pair()
    _configure(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(200, json={"keys": [public_jwk]})))
    token = _token(private, roles=["operator", "reviewer"], scopes=["mission:read", "serving:fleet-policy"])
    principal = require_principal(f"Bearer {token}", "mission:read", required_role="operator")
    assert principal.roles == ("operator",)
    assert principal.scopes == ("mission:read",)
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {token}", "serving:fleet-policy", required_role="operator")
    assert error.value.status_code == 403


def test_service_identity_without_receiver_policy_fails_closed(monkeypatch):
    private, public_jwk = _key_pair()
    _configure(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(200, json={"keys": [public_jwk]})))
    monkeypatch.delenv("PLATFORM_AUTH_SERVICE_POLICIES_JSON", raising=False)
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {_token(private)}", "mission:read", required_role="operator")
    assert error.value.status_code == 503


def test_service_receiver_policy_cannot_grant_human_reviewer_role(monkeypatch):
    private, public_jwk = _key_pair()
    _configure(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(200, json={"keys": [public_jwk]})))
    monkeypatch.setenv("PLATFORM_AUTH_SERVICE_POLICIES_JSON", json.dumps({
        "service:agentos-test": {"roles": ["reviewer"], "scopes": ["agent:approve"]},
    }))
    token = _token(private, scopes=["agent:approve"])
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {token}", "agent:approve", required_role="reviewer")
    assert error.value.status_code == 503


def test_jwks_identity_refreshes_expired_cache_for_rotation(monkeypatch):
    old_private, old_jwk = _key_pair()
    new_private, new_jwk = _key_pair()
    new_jwk["kid"] = "key-2"
    current = {"keys": [old_jwk]}

    def handler(request):
        return httpx.Response(200, json=current)

    _configure(monkeypatch, httpx.MockTransport(handler))
    require_principal(f"Bearer {_token(old_private)}", "mission:read", required_role="operator")
    current["keys"] = [old_jwk, new_jwk]
    jwks._CACHE["https://identity.example/keys"] = (0, jwks._CACHE["https://identity.example/keys"][1])
    for private, kid in ((old_private, "key-1"), (new_private, "key-2")):
        assert require_principal(f"Bearer {_token(private, kid)}", "mission:read", required_role="operator").subject == "service:agentos-test"


@pytest.mark.parametrize("status", [302, 503])
def test_jwks_identity_fails_closed_when_endpoint_unavailable(monkeypatch, status):
    private, _ = _key_pair()
    _configure(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(status, headers={"Location": "https://other.example/keys"})))
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {_token(private)}", "mission:read", required_role="operator")
    assert error.value.status_code == 503


@pytest.mark.parametrize("url", [
    "http://identity.example/keys", "https://user:secret@identity.example/keys",
    "https://identity.example/keys#fragment", "https://[invalid/keys",
])
def test_jwks_identity_rejects_unsafe_endpoint_configuration(monkeypatch, url):
    private, public_jwk = _key_pair()
    _configure(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(200, json={"keys": [public_jwk]})))
    monkeypatch.setenv("PLATFORM_AUTH_JWKS_URL", url)
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {_token(private)}", "mission:read", required_role="operator")
    assert error.value.status_code == 503


def test_jwks_identity_rejects_oversized_response(monkeypatch):
    private, _ = _key_pair()
    _configure(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(200, content=b"x" * (jwks.MAX_JWKS_BYTES + 1))))
    with pytest.raises(HTTPException) as error:
        require_principal(f"Bearer {_token(private)}", "mission:read", required_role="operator")
    assert error.value.status_code == 503
