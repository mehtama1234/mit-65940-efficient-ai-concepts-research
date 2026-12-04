"""Receiver-side authorization mapping for signed workload principals."""
from __future__ import annotations

import json
import os

MAX_POLICY_BYTES = 32 * 1024
MAX_SERVICES = 128
HUMAN_ONLY_ROLES = frozenset({"reviewer", "atlas_curator"})


class ServicePolicyError(ValueError):
    def __init__(self, message: str, *, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


def effective_service_authority(
    subject: str, token_roles: list[str], token_scopes: list[str],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Intersect token scopes with receiver policy and derive roles from that policy."""
    if not subject.startswith("service:"):
        return tuple(sorted(set(token_roles))), tuple(sorted(set(token_scopes)))
    raw = os.environ.get("PLATFORM_AUTH_SERVICE_POLICIES_JSON")
    if not raw or len(raw.encode("utf-8")) > MAX_POLICY_BYTES:
        raise ServicePolicyError("Service principal authorization policy is not configured")
    try:
        policies = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ServicePolicyError("Service principal authorization policy is invalid") from exc
    if not isinstance(policies, dict) or not policies or len(policies) > MAX_SERVICES:
        raise ServicePolicyError("Service principal authorization policy is invalid")
    policy = policies.get(subject)
    if policy is None:
        raise ServicePolicyError("Service principal is not authorized by this receiver", status_code=403)
    if not isinstance(policy, dict) or set(policy) != {"roles", "scopes"}:
        raise ServicePolicyError("Service principal authorization entry is invalid")
    roles, scopes = policy.get("roles"), policy.get("scopes")
    if (
        not isinstance(roles, list) or not isinstance(scopes, list)
        or any(not isinstance(value, str) or not value.strip() or len(value) > 128 for value in roles + scopes)
        or set(roles).intersection(HUMAN_ONLY_ROLES)
        or len(set(roles)) != len(roles) or len(set(scopes)) != len(scopes)
    ):
        raise ServicePolicyError("Service principal authorization entry is invalid")
    return tuple(sorted(set(roles))), tuple(sorted(set(scopes).intersection(token_scopes)))
