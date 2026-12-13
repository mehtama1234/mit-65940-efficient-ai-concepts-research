"""Production observability, security headers, CORS parsing, and rate-limiting middleware."""
from __future__ import annotations

import json
import logging
import os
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
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - started) * 1000.0, 2)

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
