"""HTTP connector for operator-selected roofline-router instances."""
from __future__ import annotations

import os
from urllib.parse import urlsplit, urlunsplit

import httpx

TIMEOUT = httpx.Timeout(4.0, connect=2.0)
MAX_PREFIX_CHARS = 16_384
DEFAULT_ALLOWED_ORIGINS = {
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://[::1]:8080",
}


def normalize_target(raw: str) -> str:
    parts = urlsplit(raw.strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("target must be an absolute http or https URL")
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("target URL must not contain credentials, query, or fragment")
    if parts.path not in {"", "/"}:
        raise ValueError("target must be the router base URL without a path")
    return urlunsplit((parts.scheme, parts.netloc, "", "", "")).rstrip("/")


def _origin(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if ":" in host:
        host = f"[{host}]"
    port = parts.port or (443 if parts.scheme.lower() == "https" else 80)
    return f"{parts.scheme.lower()}://{host}:{port}"


def allowed_origins() -> set[str]:
    configured = os.getenv("ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS")
    if configured is None:
        return DEFAULT_ALLOWED_ORIGINS
    origins: set[str] = set()
    for raw in configured.split(","):
        raw = raw.strip()
        if not raw:
            continue
        normalized = normalize_target(raw)
        parts = urlsplit(raw)
        if parts.path not in {"", "/"}:
            raise ValueError("fleet allowlist entries must be origins without a path")
        origins.add(_origin(normalized))
    return origins


def validate_allowed_target(target: str) -> None:
    if _origin(target) not in allowed_origins():
        raise ValueError("target origin is not in ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS")


def validate_policy(low_threshold: int, high_threshold: int, prefix_chars: int) -> None:
    if low_threshold < 0 or high_threshold <= low_threshold:
        raise ValueError("policy requires 0 <= b_on < b_off")
    if not 1 <= prefix_chars <= MAX_PREFIX_CHARS:
        raise ValueError(f"prefix_chars must be between 1 and {MAX_PREFIX_CHARS}")


async def inspect_target(client: httpx.AsyncClient, target: str) -> dict:
    result: dict = {"target": target, "telemetry_mode": "live_router_http"}
    for name, path in (("status", "/admin/status"), ("metrics", "/metrics")):
        try:
            if name == "status":
                response = await client.get(f"{target}{path}")
                response.raise_for_status()
                result[name] = response.json()
                result[f"{name}_http_status"] = response.status_code
            else:
                chunks: list[bytes] = []
                size = 0
                async with client.stream("GET", f"{target}{path}") as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_bytes():
                        kept = chunk[: max(0, 1_000_000 - size)]
                        chunks.append(kept)
                        size += len(kept)
                        if size >= 1_000_000:
                            break
                    result[name] = b"".join(chunks).decode("utf-8", errors="replace")
                    result["metrics_truncated"] = size >= 1_000_000
                    result[f"{name}_http_status"] = response.status_code
        except (httpx.HTTPError, ValueError) as exc:
            result[f"{name}_error"] = f"{type(exc).__name__}: {exc}"
    result["ok"] = "status" in result and "metrics" in result
    return result


async def apply_policy(
    client: httpx.AsyncClient,
    target: str,
    low: int,
    high: int,
    prefix_chars: int,
    *,
    admin_token: str | None = None,
) -> dict:
    tok = admin_token if admin_token is not None else os.getenv("ROOFLINE_ADMIN_TOKEN")
    headers = {"Authorization": f"Bearer {tok}"} if tok else {}
    try:
        response = await client.post(
            f"{target}/admin/policy",
            json={"low_threshold": low, "high_threshold": high, "prefix_chars": prefix_chars},
            headers=headers,
        )
        response.raise_for_status()
        return {"target": target, "ok": True, "http_status": response.status_code, "result": response.json(),
                "telemetry_mode": "live_router_http"}
    except (httpx.HTTPError, ValueError) as exc:
        return {"target": target, "ok": False, "error": f"{type(exc).__name__}: {exc}",
                "telemetry_mode": "live_router_http"}


def _parse_avg_latency_ms(metrics_text: str) -> float | None:
    lat_sum = None
    lat_count = None
    for line in metrics_text.splitlines():
        s = line.strip()
        if s.startswith("roofline_request_latency_ms_sum "):
            try:
                lat_sum = float(s.split()[-1])
            except ValueError:
                pass
        elif s.startswith("roofline_request_latency_ms_count "):
            try:
                lat_count = float(s.split()[-1])
            except ValueError:
                pass
    if lat_sum is not None and lat_count is not None and lat_count > 0:
        return round(lat_sum / lat_count, 3)
    return None


async def governed_rollout_target(
    client: httpx.AsyncClient,
    target: str,
    *,
    low: int,
    high: int,
    prefix_chars: int,
    approval_ref: str,
    rollback_ref: str,
    kill_max_avg_latency_ms: float = 250.0,
    admin_token: str | None = None,
) -> dict:
    """Snapshot current policy, apply candidate policy, verify canary metrics, and auto-rollback on kill-criterion breach."""
    import hashlib
    import json

    # 1. Pre-change snapshot (fail closed if target cannot be snapshotted)
    pre = await inspect_target(client, target)
    if not pre["ok"]:
        return {
            "target": target,
            "ok": False,
            "outcome": "aborted_before_apply",
            "approval_ref": approval_ref,
            "rollback_ref": rollback_ref,
            "error": pre.get("status_error") or pre.get("metrics_error") or "pre-change snapshot failed",
            "rollback_snapshot": None,
            "telemetry_mode": "live_router_http",
            "claims_allowed": False,
        }

    st_before = pre["status"]
    thr_before = st_before.get("thresholds", {})
    rollback_snapshot = {
        "low_threshold": int(thr_before.get("low", 18)),
        "high_threshold": int(thr_before.get("high", 24)),
        "prefix_chars": int(st_before.get("prefix_chars", 512)),
    }

    # 2. Apply candidate policy
    applied = await apply_policy(client, target, low, high, prefix_chars, admin_token=admin_token)
    if not applied["ok"]:
        return {
            "target": target,
            "ok": False,
            "outcome": "apply_failed",
            "approval_ref": approval_ref,
            "rollback_ref": rollback_ref,
            "rollback_snapshot": rollback_snapshot,
            "error": applied.get("error", "apply_policy failed"),
            "telemetry_mode": "live_router_http",
            "claims_allowed": False,
        }

    # 3. Canary verification (status + Prometheus metrics + kill-criterion check)
    canary = await inspect_target(client, target)
    avg_lat_ms = _parse_avg_latency_ms(canary.get("metrics", "")) if canary.get("ok") else None
    applied_thr = (canary.get("status") or {}).get("thresholds", {})
    thresholds_match = applied_thr.get("low") == low and applied_thr.get("high") == high
    latency_breached = avg_lat_ms is not None and avg_lat_ms > kill_max_avg_latency_ms

    canary_healthy = bool(canary.get("ok") and thresholds_match and not latency_breached)
    rollback_result = None
    breach_reason = ""

    if not canary_healthy:
        if not canary.get("ok"):
            breach_reason = canary.get("status_error") or canary.get("metrics_error") or "canary health probe failed"
        elif not thresholds_match:
            breach_reason = f"applied thresholds {applied_thr} did not match requested {low}/{high}"
        else:
            breach_reason = f"observed avg latency {avg_lat_ms} ms exceeded kill ceiling {kill_max_avg_latency_ms} ms"
        rollback_result = await apply_policy(
            client,
            target,
            rollback_snapshot["low_threshold"],
            rollback_snapshot["high_threshold"],
            rollback_snapshot["prefix_chars"],
            admin_token=admin_token,
        )
        outcome = "auto_rolled_back" if rollback_result["ok"] else "rollback_failed"
    else:
        outcome = "canary_passed"

    receipt_core = {
        "target": target,
        "approval_ref": approval_ref,
        "rollback_ref": rollback_ref,
        "requested_policy": {"low_threshold": low, "high_threshold": high, "prefix_chars": prefix_chars},
        "rollback_snapshot": rollback_snapshot,
        "observed_avg_latency_ms": avg_lat_ms,
        "kill_max_avg_latency_ms": kill_max_avg_latency_ms,
        "outcome": outcome,
    }
    receipt_sha256 = hashlib.sha256(
        json.dumps(receipt_core, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    return {
        "target": target,
        "ok": outcome == "canary_passed",
        "outcome": outcome,
        "approval_ref": approval_ref,
        "rollback_ref": rollback_ref,
        "rollback_snapshot": rollback_snapshot,
        "canary": {
            "healthy": canary_healthy,
            "observed_avg_latency_ms": avg_lat_ms,
            "kill_max_avg_latency_ms": kill_max_avg_latency_ms,
            "breach_reason": breach_reason,
        },
        "rollback_applied": rollback_result,
        "receipt_sha256": receipt_sha256,
        "telemetry_mode": "live_router_http",
        "claims_allowed": False,
    }


async def rollback_target(
    client: httpx.AsyncClient,
    target: str,
    *,
    low: int,
    high: int,
    prefix_chars: int,
    rollback_ref: str,
    admin_token: str | None = None,
) -> dict:
    """Explicitly revert a router target to a pinned rollback policy snapshot."""
    res = await apply_policy(client, target, low, high, prefix_chars, admin_token=admin_token)
    return {
        **res,
        "outcome": "manual_rolled_back" if res["ok"] else "rollback_failed",
        "rollback_ref": rollback_ref,
        "claims_allowed": False,
    }
