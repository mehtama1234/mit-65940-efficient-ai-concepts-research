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


async def apply_policy(client: httpx.AsyncClient, target: str, low: int, high: int, prefix_chars: int) -> dict:
    try:
        response = await client.post(
            f"{target}/admin/policy",
            json={"low_threshold": low, "high_threshold": high, "prefix_chars": prefix_chars},
        )
        response.raise_for_status()
        return {"target": target, "ok": True, "http_status": response.status_code, "result": response.json(),
                "telemetry_mode": "live_router_http"}
    except (httpx.HTTPError, ValueError) as exc:
        return {"target": target, "ok": False, "error": f"{type(exc).__name__}: {exc}",
                "telemetry_mode": "live_router_http"}
