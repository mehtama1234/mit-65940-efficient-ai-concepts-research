"""Bounded HTTPS JWKS loading for platform access-token verification."""
from __future__ import annotations

import json
import os
import threading
import time
from urllib.parse import urlsplit

import httpx
import jwt

MAX_JWKS_BYTES = 64 * 1024
MAX_JWKS_KEYS = 32
_CACHE: dict[str, tuple[float, dict[str, object]]] = {}
_LOCK = threading.Lock()


class JWKSConfigurationError(ValueError):
    """The JWKS endpoint or response cannot be trusted or used."""


class UnknownSigningKeyError(ValueError):
    """The configured issuer's current JWKS has no key for this token ID."""


def _validate_url(url: str) -> None:
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise JWKSConfigurationError("JWKS URL is invalid") from exc
    if (
        parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
        or parsed.fragment or len(url) > 2048
    ):
        raise JWKSConfigurationError("JWKS URL must be a bounded HTTPS URL without embedded credentials or fragment")


def _fetch_jwks(url: str) -> dict[str, object]:
    """Fetch one bounded response without redirects, ambient proxies, or long waits."""
    started = time.monotonic()
    try:
        with httpx.Client(timeout=httpx.Timeout(2.0, connect=1.0), follow_redirects=False, trust_env=False) as client:
            with client.stream("GET", url, headers={"Accept": "application/json"}) as response:
                if response.status_code != 200:
                    raise JWKSConfigurationError("JWKS endpoint did not return HTTP 200")
                body = bytearray()
                for chunk in response.iter_bytes():
                    if time.monotonic() - started > 3.0:
                        raise JWKSConfigurationError("JWKS endpoint exceeded the total read time limit")
                    body.extend(chunk)
                    if len(body) > MAX_JWKS_BYTES:
                        raise JWKSConfigurationError("JWKS response exceeds the configured size limit")
        value = json.loads(body)
    except JWKSConfigurationError:
        raise
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        raise JWKSConfigurationError("JWKS endpoint could not be read") from exc
    if not isinstance(value, dict):
        raise JWKSConfigurationError("JWKS response must be an object")
    return value


def _public_keys(document: dict[str, object]) -> dict[str, object]:
    entries = document.get("keys")
    if not isinstance(entries, list) or not entries or len(entries) > MAX_JWKS_KEYS:
        raise JWKSConfigurationError("JWKS must contain between 1 and 32 keys")
    keys: dict[str, object] = {}
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise JWKSConfigurationError("JWKS key entries must be objects")
        kid = entry.get("kid")
        if not isinstance(kid, str) or not kid.strip() or len(kid) > 128 or kid in seen:
            raise JWKSConfigurationError("JWKS key IDs must be unique non-empty strings")
        seen.add(kid)
        if entry.get("kty") != "RSA" or entry.get("use", "sig") != "sig" or entry.get("alg", "RS256") != "RS256":
            continue
        key_ops = entry.get("key_ops")
        if key_ops is not None and (not isinstance(key_ops, list) or "verify" not in key_ops):
            continue
        if any(name in entry for name in ("d", "p", "q", "dp", "dq", "qi", "oth")):
            raise JWKSConfigurationError("JWKS must contain public keys only")
        try:
            key = jwt.PyJWK.from_dict(entry, algorithm="RS256").key
            numbers = key.public_numbers()
            if not 2048 <= numbers.n.bit_length() <= 8192 or numbers.e < 3 or numbers.e % 2 == 0:
                raise JWKSConfigurationError("JWKS RSA key strength or exponent is outside the accepted bounds")
            keys[kid] = key
        except JWKSConfigurationError:
            raise
        except (jwt.PyJWTError, TypeError, ValueError) as exc:
            raise JWKSConfigurationError("JWKS contains an invalid RS256 public key") from exc
    if not keys:
        raise JWKSConfigurationError("JWKS contains no supported RS256 signing keys")
    return keys


def load_signing_key(url: str, kid: str) -> object:
    """Return a cached issuer key, refreshing expired JWKS and failing closed."""
    _validate_url(url)
    if not isinstance(kid, str) or not kid.strip() or len(kid) > 128:
        raise UnknownSigningKeyError("Bearer token key ID is missing or invalid")
    try:
        ttl = int(os.environ.get("PLATFORM_AUTH_JWKS_CACHE_SECONDS", "300"))
    except (TypeError, ValueError) as exc:
        raise JWKSConfigurationError("JWKS cache duration configuration is invalid") from exc
    if not 30 <= ttl <= 3600:
        raise JWKSConfigurationError("JWKS cache duration must be between 30 and 3600 seconds")

    now = time.monotonic()
    with _LOCK:
        cached = _CACHE.get(url)
        if cached and cached[0] > now:
            keys = cached[1]
            if kid not in keys:
                raise UnknownSigningKeyError("Bearer token key ID is missing or unknown")
            return keys[kid]
        document = _fetch_jwks(url)
        keys = _public_keys(document)
        _CACHE[url] = (now + ttl, keys)
        for stale_url, (expires, _) in list(_CACHE.items()):
            if expires <= now:
                del _CACHE[stale_url]
        if len(_CACHE) > 16:
            oldest = min(_CACHE, key=lambda key: _CACHE[key][0])
            del _CACHE[oldest]
    if kid not in keys:
        raise UnknownSigningKeyError("Bearer token key ID is missing or unknown")
    return keys[kid]


def clear_cache_for_tests() -> None:
    """Reset module cache between isolated verifier tests."""
    with _LOCK:
        _CACHE.clear()
