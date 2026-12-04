"""FastAPI + httpx OpenAI-compatible reverse proxy with prefix-affinity routing and speculation hysteresis."""

from __future__ import annotations

import asyncio
import copy
import hmac
import os
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse

from roofline_router.hysteresis import PrefixAffinityRing, RouteDecision, SpeculationHysteresis
from roofline_router.metrics import PROMETHEUS_CONTENT_TYPE, RouterMetrics


@dataclass(frozen=True)
class RouterConfig:
    """Configuration for the roofline-router reverse proxy."""

    backends: list[str]
    low_threshold: int = 18
    high_threshold: int = 24
    prefix_chars: int = 512
    virtual_nodes: int = 64
    max_worker_inflight: int | None = None
    timeout_seconds: float = 60.0
    initial_speculation: bool = True
    # Experiment-only fixed setting for paired static baselines. Production defaults
    # to adaptive hysteresis; fixed overrides should be used only in comparisons.
    speculation_override: bool | None = None


class RouterState:
    """Mutable async runtime state shared across requests."""

    def __init__(self, config: RouterConfig) -> None:
        self.config = config
        self.hysteresis = SpeculationHysteresis(
            low_threshold=config.low_threshold,
            high_threshold=config.high_threshold,
            initial_enabled=config.initial_speculation,
        )
        self.ring = PrefixAffinityRing(
            config.backends,
            prefix_chars=config.prefix_chars,
            virtual_nodes=config.virtual_nodes,
            max_worker_inflight=config.max_worker_inflight,
        )
        self.metrics = RouterMetrics(backends=self.ring.backends)
        self.active_concurrency: int = 0
        self.worker_inflight: dict[str, int] = {b: 0 for b in self.ring.backends}
        self._lock = asyncio.Lock()

        self.metrics.set_live_state(
            active_concurrency=0,
            speculation_enabled=(
                config.speculation_override
                if config.speculation_override is not None
                else self.hysteresis.enabled
            ),
            toggle_count=self.hysteresis.toggle_count,
        )

    async def acquire(
        self, messages: list[dict[str, Any]] | None
    ) -> tuple[RouteDecision, bool, int]:
        """Atomically increment concurrency, update hysteresis, and pick a backend worker."""
        async with self._lock:
            self.active_concurrency += 1
            concurrency = self.active_concurrency
            speculation_enabled = (
                self.config.speculation_override
                if self.config.speculation_override is not None
                else self.hysteresis.update(concurrency)
            )
            decision = self.ring.route(messages, self.worker_inflight)
            self.worker_inflight[decision.worker] = (
                self.worker_inflight.get(decision.worker, 0) + 1
            )
            self.metrics.set_live_state(
                active_concurrency=concurrency,
                speculation_enabled=speculation_enabled,
                toggle_count=self.hysteresis.toggle_count,
            )
            return decision, speculation_enabled, concurrency

    async def release(
        self,
        *,
        worker: str,
        prefix_hit: bool,
        latency_ms: float,
    ) -> None:
        """Atomically decrement concurrency, update hysteresis, and record metrics."""
        async with self._lock:
            self.active_concurrency = max(0, self.active_concurrency - 1)
            self.worker_inflight[worker] = max(0, self.worker_inflight.get(worker, 0) - 1)
            speculation_enabled = (
                self.config.speculation_override
                if self.config.speculation_override is not None
                else self.hysteresis.update(self.active_concurrency)
            )
            self.metrics.set_live_state(
                active_concurrency=self.active_concurrency,
                speculation_enabled=speculation_enabled,
                toggle_count=self.hysteresis.toggle_count,
            )
            self.metrics.record_request_complete(
                worker=worker,
                prefix_hit=prefix_hit,
                latency_ms=latency_ms,
            )

    async def reload_policy(
        self,
        *,
        low_threshold: int,
        high_threshold: int,
        prefix_chars: int | None = None,
    ) -> dict[str, Any]:
        """Atomically hot-reload hysteresis thresholds and prefix affinity window without dropping traffic."""
        if low_threshold < 0 or high_threshold <= low_threshold:
            raise ValueError("Expected 0 <= low_threshold < high_threshold")
        async with self._lock:
            prev_toggles = self.hysteresis.toggle_count
            prev_enabled = self.hysteresis.enabled
            new_hyst = SpeculationHysteresis(
                low_threshold=low_threshold,
                high_threshold=high_threshold,
                initial_enabled=prev_enabled,
            )
            new_hyst._toggle_count = prev_toggles
            spec_now = new_hyst.update(self.active_concurrency)
            self.hysteresis = new_hyst
            if prefix_chars is not None and prefix_chars > 0:
                self.ring.prefix_chars = prefix_chars
            self.metrics.record_policy_reload()
            self.metrics.set_live_state(
                active_concurrency=self.active_concurrency,
                speculation_enabled=spec_now,
                toggle_count=self.hysteresis.toggle_count,
            )
            return self.status_snapshot()

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "backends": list(self.ring.backends),
            "active_concurrency": self.active_concurrency,
            "speculation_enabled": (
                self.config.speculation_override
                if self.config.speculation_override is not None
                else self.hysteresis.enabled
            ),
            "speculation_override": self.config.speculation_override,
            "toggle_count": self.hysteresis.toggle_count,
            "policy_reloads": self.metrics.policy_reloads_total,
            "prefix_chars": self.ring.prefix_chars,
            "thresholds": {
                "low": self.hysteresis.low_threshold,
                "high": self.hysteresis.high_threshold,
            },
            "worker_inflight": dict(self.worker_inflight),
        }


def _apply_speculation_flag(payload: dict[str, Any], speculation_enabled: bool) -> dict[str, Any]:
    """Inject or strip ``extra_body.use_speculative_decoding`` on a shallow-copied payload."""
    forwarded = copy.deepcopy(payload)
    extra_body = forwarded.get("extra_body")

    if speculation_enabled:
        if not isinstance(extra_body, dict):
            extra_body = {}
        extra_body["use_speculative_decoding"] = True
        forwarded["extra_body"] = extra_body
    else:
        if isinstance(extra_body, dict):
            extra_body.pop("use_speculative_decoding", None)
            if not extra_body:
                forwarded.pop("extra_body", None)
            else:
                forwarded["extra_body"] = extra_body

    return forwarded


def create_app(
    config: RouterConfig,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
    client: httpx.AsyncClient | None = None,
    admin_token: str | None = None,
) -> FastAPI:
    """Create a FastAPI OpenAI-compatible reverse proxy application."""
    state = RouterState(config)
    configured_admin_token = admin_token if admin_token is not None else os.getenv("ROOFLINE_ADMIN_TOKEN")
    owns_client = client is None
    http_client: httpx.AsyncClient | None = client

    def _get_client() -> httpx.AsyncClient:
        nonlocal http_client
        if http_client is None:
            http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(config.timeout_seconds),
                transport=transport,
            )
        return http_client

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        _get_client()
        try:
            yield
        finally:
            if owns_client and http_client is not None:
                await http_client.aclose()

    app = FastAPI(
        title="roofline-router",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.router = state

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return state.status_snapshot()

    @app.get("/admin/status")
    async def admin_status() -> dict[str, Any]:
        return state.status_snapshot()

    @app.post("/admin/policy")
    async def admin_reload_policy(request: Request) -> dict[str, Any]:
        if not configured_admin_token:
            raise HTTPException(status_code=503, detail="Policy administration is disabled: ROOFLINE_ADMIN_TOKEN is not configured")
        authorization = request.headers.get("authorization", "")
        scheme, _, supplied_token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not supplied_token or not hmac.compare_digest(
            supplied_token.encode("utf-8"), configured_admin_token.encode("utf-8")
        ):
            raise HTTPException(status_code=401, detail="Valid bearer token required for policy administration")
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON body: {exc}") from exc
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object")
        try:
            low = int(body["low_threshold"])
            high = int(body["high_threshold"])
            pchars = int(body["prefix_chars"]) if body.get("prefix_chars") is not None else None
            return await state.reload_policy(low_threshold=low, high_threshold=high, prefix_chars=pchars)
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/metrics")
    async def metrics() -> PlainTextResponse:
        return PlainTextResponse(
            content=state.metrics.render_prometheus(),
            media_type=PROMETHEUS_CONTENT_TYPE,
        )

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request) -> Response:
        try:
            payload = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON body: {exc}") from exc

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Request body must be a JSON object")

        messages = payload.get("messages")
        if messages is not None and not isinstance(messages, list):
            raise HTTPException(status_code=400, detail="'messages' must be a list")

        start_ns = time.perf_counter_ns()
        decision, speculation_enabled, _concurrency = await state.acquire(messages)

        roofline_headers = {
            "X-Roofline-Speculation": "on" if speculation_enabled else "off",
            "X-Roofline-Worker": decision.worker,
            "X-Roofline-Prefix-Hit": "true" if decision.prefix_hit else "false",
        }
        forward_headers = dict(roofline_headers)
        auth_header = request.headers.get("authorization")
        if auth_header:
            forward_headers["Authorization"] = auth_header

        forwarded_payload = _apply_speculation_flag(payload, speculation_enabled)
        target_url = f"{decision.worker}/v1/chat/completions"

        try:
            upstream = await _get_client().post(
                target_url,
                json=forwarded_payload,
                headers=forward_headers,
            )
        except httpx.HTTPError as exc:
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            await state.release(
                worker=decision.worker,
                prefix_hit=decision.prefix_hit,
                latency_ms=elapsed_ms,
            )
            return JSONResponse(
                status_code=502,
                content={
                    "error": {
                        "message": f"Upstream backend error ({decision.worker}): {exc}",
                        "type": "upstream_error",
                    }
                },
                headers=roofline_headers,
            )

        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        await state.release(
            worker=decision.worker,
            prefix_hit=decision.prefix_hit,
            latency_ms=elapsed_ms,
        )

        content_type = upstream.headers.get("content-type", "application/json")
        if "application/json" in content_type:
            try:
                body = upstream.json()
                return JSONResponse(
                    status_code=upstream.status_code,
                    content=body,
                    headers=roofline_headers,
                )
            except ValueError:
                pass

        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            media_type=content_type,
            headers=roofline_headers,
        )

    return app
