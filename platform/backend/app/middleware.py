"""Production observability, security headers, CORS parsing, and rate-limiting middleware."""
from __future__ import annotations

import json
import logging
import math
import os
import re
import threading
import time
import uuid
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("rooflineos.http")

DEFAULT_LOCAL_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

_ALLOWED_HTTP_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"})
_NUMERIC_SEGMENT_RE = re.compile(r"^\d+$")
_UUID_SEGMENT_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_HEX_TOKEN_SEGMENT_RE = re.compile(r"^[0-9a-fA-F]{16,}$")
_MAX_TRACKED_PATH_GROUPS = 256

_HTTP_METRICS_LOCK = threading.Lock()
_HTTP_REQUEST_COUNTS: dict[tuple[str, str, str], int] = defaultdict(int)
_HTTP_DURATION_SUM_MS: dict[tuple[str, str], float] = defaultdict(float)
_HTTP_DURATION_COUNT: dict[tuple[str, str], int] = defaultdict(int)
_KNOWN_PATH_GROUPS: set[str] = set()


def _escape_prom_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def normalize_path_group(path: str) -> str:
    """Normalize dynamic path segments (numeric IDs, UUIDs, long hex tokens) to /:id."""
    clean = (path or "/").split("?", 1)[0].strip()
    if not clean or clean == "/":
        return "/"
    segments = [seg for seg in clean.split("/") if seg]
    if not segments:
        return "/"
    normalized: list[str] = []
    for seg in segments:
        if (
            _NUMERIC_SEGMENT_RE.match(seg)
            or _UUID_SEGMENT_RE.match(seg)
            or _HEX_TOKEN_SEGMENT_RE.match(seg)
        ):
            normalized.append(":id")
        else:
            normalized.append(seg)
    return "/" + "/".join(normalized)


def record_http_metric(method: str, path: str, status_code: int, duration_ms: float) -> None:
    """Record a single HTTP request observation in the thread-safe in-memory RED store."""
    norm_method = method.upper() if isinstance(method, str) and method.upper() in _ALLOWED_HTTP_METHODS else "OTHER"
    path_group = normalize_path_group(path)
    status_int = int(status_code)
    status_class = f"{status_int // 100}xx" if 100 <= status_int <= 599 else "other"
    safe_duration = float(duration_ms) if math.isfinite(float(duration_ms)) and float(duration_ms) >= 0.0 else 0.0

    with _HTTP_METRICS_LOCK:
        if path_group not in _KNOWN_PATH_GROUPS:
            if len(_KNOWN_PATH_GROUPS) < _MAX_TRACKED_PATH_GROUPS:
                _KNOWN_PATH_GROUPS.add(path_group)
            else:
                path_group = "/:other"
        _HTTP_REQUEST_COUNTS[(norm_method, path_group, status_class)] += 1
        _HTTP_DURATION_SUM_MS[(norm_method, path_group)] += safe_duration
        _HTTP_DURATION_COUNT[(norm_method, path_group)] += 1


def reset_http_metrics() -> None:
    """Clear in-memory HTTP RED counters (intended for unit tests)."""
    with _HTTP_METRICS_LOCK:
        _HTTP_REQUEST_COUNTS.clear()
        _HTTP_DURATION_SUM_MS.clear()
        _HTTP_DURATION_COUNT.clear()
        _KNOWN_PATH_GROUPS.clear()


def render_http_metrics_prometheus() -> str:
    """Render bounded HTTP RED metrics in Prometheus text exposition format."""
    with _HTTP_METRICS_LOCK:
        req_snapshot = sorted(_HTTP_REQUEST_COUNTS.items())
        dur_sum_snapshot = sorted(_HTTP_DURATION_SUM_MS.items())
        dur_count_snapshot = sorted(_HTTP_DURATION_COUNT.items())

    lines: list[str] = [
        "# HELP roofline_http_requests_total Total HTTP requests handled by RooflineOS backend grouped by method, normalized path group, and status class.",
        "# TYPE roofline_http_requests_total counter",
    ]
    for (method, path_group, status_class), count in req_snapshot:
        labels = (
            f'method="{_escape_prom_label(method)}",'
            f'path_group="{_escape_prom_label(path_group)}",'
            f'status_class="{_escape_prom_label(status_class)}"'
        )
        lines.append(f"roofline_http_requests_total{{{labels}}} {count}")

    lines.extend(
        (
            "# HELP roofline_http_request_duration_ms_sum Total HTTP request duration in milliseconds grouped by method and normalized path group.",
            "# TYPE roofline_http_request_duration_ms_sum counter",
        )
    )
    for (method, path_group), total_ms in dur_sum_snapshot:
        labels = (
            f'method="{_escape_prom_label(method)}",'
            f'path_group="{_escape_prom_label(path_group)}"'
        )
        lines.append(f"roofline_http_request_duration_ms_sum{{{labels}}} {total_ms:.12g}")

    lines.extend(
        (
            "# HELP roofline_http_request_duration_ms_count Total HTTP request duration observations grouped by method and normalized path group.",
            "# TYPE roofline_http_request_duration_ms_count counter",
        )
    )
    for (method, path_group), count in dur_count_snapshot:
        labels = (
            f'method="{_escape_prom_label(method)}",'
            f'path_group="{_escape_prom_label(path_group)}"'
        )
        lines.append(f"roofline_http_request_duration_ms_count{{{labels}}} {count}")

    return "\n".join(lines) + "\n"


def parse_cors_origins() -> list[str]:
    """Read ROOFLINE_CORS_ORIGINS env var; default to explicit local dev origins."""
    raw = os.environ.get("ROOFLINE_CORS_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_LOCAL_CORS_ORIGINS)
    if raw == "*":
        return ["*"]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


class RequestObservabilityAndSecurityMiddleware(BaseHTTPMiddleware):
    """Propagate X-Request-Id, log structured request timings, and attach security headers."""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
            record_http_metric(request.method, request.url.path, 500, duration_ms)
            raise
        duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
        record_http_metric(request.method, request.url.path, response.status_code, duration_ms)

        response.headers["X-Request-Id"] = request_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")

        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                }
            )
        )
        return response


class SlidingWindowRateLimitMiddleware(BaseHTTPMiddleware):
    """Optional in-memory sliding-window rate limiter for POST compute/compile endpoints.

    Controlled by ROOFLINE_RATE_LIMIT_RPM (requests per minute per client IP).
    Defaults to 0 (disabled) so local dev and automated test suites are unaffected unless enabled.
    """

    def __init__(self, app, *, max_rpm: int | None = None, window_seconds: float = 60.0):
        super().__init__(app)
        self._explicit_max_rpm = max_rpm
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _effective_limit(self) -> int:
        if self._explicit_max_rpm is not None:
            return self._explicit_max_rpm
        raw = os.environ.get("ROOFLINE_RATE_LIMIT_RPM", "0").strip()
        try:
            return max(0, int(raw))
        except ValueError:
            return 0

    async def dispatch(self, request: Request, call_next):
        limit = self._effective_limit()
        if limit <= 0 or request.method != "POST":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        cutoff = now - self._window_seconds

        with self._lock:
            bucket = self._buckets[client_ip]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(self._window_seconds - (now - bucket[0])))
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded for compute endpoint",
                        "retry_after_seconds": retry_after,
                    },
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)

        return await call_next(request)
