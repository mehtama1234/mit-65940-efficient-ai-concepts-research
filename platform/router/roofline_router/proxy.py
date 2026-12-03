"""FastAPI + httpx OpenAI-compatible reverse proxy with prefix-affinity routing and speculation hysteresis."""

from __future__ import annotations

import asyncio
import copy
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
            speculation_enabled=self.hysteresis.enabled,
            toggle_count=self.hysteresis.toggle_count,
        )

    async def acquire(
        self, messages: list[dict[str, Any]] | None
    ) -> tuple[RouteDecision, bool, int]:
        """Atomically increment concurrency, update hysteresis, and pick a backend worker."""
        async with self._lock:
            self.active_concurrency += 1
            concurrency = self.active_concurrency
            speculation_enabled = self.hysteresis.update(concurrency)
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
            speculation_enabled = self.hysteresis.update(self.active_concurrency)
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
) -> FastAPI:
    """Create a FastAPI OpenAI-compatible reverse proxy application."""
    state = RouterState(config)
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
        return {
            "status": "ok",
            "backends": list(state.ring.backends),
            "active_concurrency": state.active_concurrency,
            "speculation_enabled": state.hysteresis.enabled,
            "toggle_count": state.hysteresis.toggle_count,
            "thresholds": {
                "low": state.hysteresis.low_threshold,
                "high": state.hysteresis.high_threshold,
            },
            "worker_inflight": dict(state.worker_inflight),
        }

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
