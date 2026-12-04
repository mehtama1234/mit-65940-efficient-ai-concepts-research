"""Self-contained async diurnal load-test harness for roofline-router.

Boots two in-process mock OpenAI-compatible workers and a roofline-router
instance via ASGI/httpx, then executes mixed low-batch, high-batch, and
shared-prefix agent traffic to verify latency, prefix affinity, speculation
hysteresis toggles, and Prometheus metrics output.
"""

from __future__ import annotations

import asyncio
import math
import time
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import FastAPI, Request

from roofline_router.proxy import RouterConfig, create_app


class MultiHostASGITransport(httpx.AsyncBaseTransport):
    """Dispatches httpx requests to in-process ASGI apps keyed by scheme://host."""

    def __init__(self, routes: dict[str, FastAPI]) -> None:
        self._transports = {
            origin.rstrip("/"): httpx.ASGITransport(app=app)
            for origin, app in routes.items()
        }

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        origin = f"{request.url.scheme}://{request.url.netloc.decode('ascii')}"
        transport = self._transports.get(origin)
        if transport is None:
            raise httpx.ConnectError(f"Unknown in-process mock origin: {origin}")
        return await transport.handle_async_request(request)

    async def aclose(self) -> None:
        for transport in self._transports.values():
            await transport.aclose()


def create_mock_openai_worker(
    worker_name: str,
    *,
    base_delay_ms: float = 12.0,
    spike_delay_ms: float = 55.0,
) -> FastAPI:
    """Create a mock OpenAI-compatible worker that simulates roofline latency physics."""
    worker_app = FastAPI(title=f"mock-worker-{worker_name}")
    inflight = 0
    inflight_lock = asyncio.Lock()
    observed_speculation: list[bool] = []
    worker_app.state.observed_speculation = observed_speculation

    @worker_app.post("/v1/chat/completions")
    async def completions(request: Request) -> dict[str, Any]:
        nonlocal inflight
        body = await request.json()
        extra_body = body.get("extra_body")
        use_spec = bool(
            isinstance(extra_body, dict) and extra_body.get("use_speculative_decoding") is True
        )
        prefix_hit = request.headers.get("x-roofline-prefix-hit") == "true"

        async with inflight_lock:
            inflight += 1
            current_load = inflight
            observed_speculation.append(use_spec)

        try:
            # Simulate KV-cache prefix reuse discount and batch contention.
            delay_ms = spike_delay_ms if body.get("metadata", {}).get("phase") == "burst" else base_delay_ms
            if prefix_hit:
                delay_ms *= 0.65
            if use_spec and current_load <= 12:
                delay_ms *= 0.80
            elif use_spec and current_load > 12:
                delay_ms *= 1.35
            await asyncio.sleep(delay_ms / 1000.0)
        finally:
            async with inflight_lock:
                inflight = max(0, inflight - 1)

        return {
            "id": f"chatcmpl-{worker_name}",
            "object": "chat.completion",
            "model": body.get("model", "mock-llm-8b"),
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": f"ok from {worker_name} (spec={use_spec})",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 64, "completion_tokens": 16, "total_tokens": 80},
        }

    return worker_app


@dataclass(frozen=True)
class BenchmarkReport:
    policy: str
    total_requests: int
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    prefix_hits: int
    prefix_hit_rate: float
    speculation_on_requests: int
    speculation_off_requests: int
    speculation_toggles: int
    worker_counts: dict[str, int]
    prometheus_metrics: str


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    rank = max(0, min(len(sorted_values) - 1, math.ceil((pct / 100.0) * len(sorted_values)) - 1))
    return sorted_values[rank]


async def run_benchmark(
    *,
    low_threshold: int = 18,
    high_threshold: int = 24,
    prefix_chars: int = 512,
    max_requests: int | None = None,
    policy: str = "hysteresis",
) -> BenchmarkReport:
    """Execute one fixed offered workload against a mock router policy."""
    overrides = {"hysteresis": None, "always_on": True, "always_off": False}
    if policy not in overrides:
        raise ValueError(f"Unknown policy {policy!r}; expected one of {tuple(overrides)}")
    worker_a = "http://worker-a"
    worker_b = "http://worker-b"
    mock_a = create_mock_openai_worker("worker-a")
    mock_b = create_mock_openai_worker("worker-b")

    low_thr = max(1, low_threshold)
    high_thr = max(low_thr + 1, high_threshold)
    low_conc = min(6, max(2, low_thr - 1)) if low_thr > 2 else 1
    burst_count = max(32, high_thr + 8)
    planned_request_count = 24 + burst_count + 16
    if max_requests is not None and planned_request_count > max_requests:
        raise ValueError(
            f"Benchmark requires {planned_request_count} requests, exceeding the {max_requests}-request ceiling"
        )

    backend_transport = MultiHostASGITransport({worker_a: mock_a, worker_b: mock_b})
    config = RouterConfig(
        backends=[worker_a, worker_b],
        low_threshold=low_thr,
        high_threshold=high_thr,
        prefix_chars=prefix_chars,
        speculation_override=overrides[policy],
    )
    router_app = create_app(config, transport=backend_transport)

    shared_system_prompts = [
        "You are an autonomous compiler optimization agent analyzing GPU roofline bottlenecks.",
        "You are a KV-cache memory planner tracking paged attention block allocation.",
        "You are a speculative decoding verifier inspecting draft acceptance lengths.",
    ]

    latencies_ms: list[float] = []
    prefix_hits = 0
    spec_on = 0
    spec_off = 0
    worker_counts: dict[str, int] = {worker_a: 0, worker_b: 0}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=router_app),
        base_url="http://router",
    ) as client:
        async def send_one(system_prompt: str, turn: int, phase: str) -> None:
            nonlocal prefix_hits, spec_on, spec_off
            payload = {
                "model": "mock-llm-8b",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Phase={phase} turn={turn}: evaluate decode latency."},
                ],
                "metadata": {"phase": phase},
            }
            t0 = time.perf_counter_ns()
            resp = await client.post("/v1/chat/completions", json=payload)
            elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
            resp.raise_for_status()

            latencies_ms.append(elapsed_ms)
            if resp.headers.get("x-roofline-prefix-hit") == "true":
                prefix_hits += 1
            if resp.headers.get("x-roofline-speculation") == "on":
                spec_on += 1
            else:
                spec_off += 1
            worker = resp.headers.get("x-roofline-worker", "unknown")
            worker_counts[worker] = worker_counts.get(worker, 0) + 1

        # Phase 1: Low-batch shared-prefix agent loops (speculation ON).
        sem_low = asyncio.Semaphore(low_conc)

        async def run_low(idx: int) -> None:
            async with sem_low:
                await send_one(shared_system_prompts[idx % len(shared_system_prompts)], idx, "low")

        await asyncio.gather(*(run_low(i) for i in range(24)))

        # Phase 2: High-batch burst (crosses >= high_thr, toggles speculation OFF).
        await asyncio.gather(
            *(
                send_one(shared_system_prompts[i % len(shared_system_prompts)], i, "burst")
                for i in range(burst_count)
            )
        )

        # Phase 3: Cool-down recovery (concurrency = 4 -> <= 18, toggles speculation back ON).
        sem_recover = asyncio.Semaphore(4)

        async def run_recover(idx: int) -> None:
            async with sem_recover:
                await send_one(
                    shared_system_prompts[idx % len(shared_system_prompts)], idx, "recover"
                )

        await asyncio.gather(*(run_recover(i) for i in range(16)))

        metrics_resp = await client.get("/metrics")
        metrics_resp.raise_for_status()
        prometheus_text = metrics_resp.text

        health_resp = await client.get("/health")
        health_resp.raise_for_status()
        toggle_count = int(health_resp.json()["toggle_count"])

    await backend_transport.aclose()

    sorted_lat = sorted(latencies_ms)
    total = len(sorted_lat)
    return BenchmarkReport(
        policy=policy,
        total_requests=total,
        p50_latency_ms=_percentile(sorted_lat, 50),
        p95_latency_ms=_percentile(sorted_lat, 95),
        p99_latency_ms=_percentile(sorted_lat, 99),
        prefix_hits=prefix_hits,
        prefix_hit_rate=(prefix_hits / total) if total else 0.0,
        speculation_on_requests=spec_on,
        speculation_off_requests=spec_off,
        speculation_toggles=toggle_count,
        worker_counts=worker_counts,
        prometheus_metrics=prometheus_text,
    )


async def run_policy_comparison(
    *, low_threshold: int = 18, high_threshold: int = 24, max_requests: int | None = None
) -> dict[str, BenchmarkReport]:
    """Replay the same synthetic diurnal workload against static and adaptive policies."""
    reports: dict[str, BenchmarkReport] = {}
    for policy in ("always_on", "always_off", "hysteresis"):
        reports[policy] = await run_benchmark(
            low_threshold=low_threshold,
            high_threshold=high_threshold,
            max_requests=max_requests,
            policy=policy,
        )
    return reports


def format_report(report: BenchmarkReport) -> str:
    lines = [
        f"=== roofline-router Diurnal Benchmark ({report.policy}) ===",
        f"Total Requests:            {report.total_requests}",
        f"Latency P50 / P95 / P99:   {report.p50_latency_ms:.2f} ms / {report.p95_latency_ms:.2f} ms / {report.p99_latency_ms:.2f} ms",
        f"Prefix-Cache Hits:         {report.prefix_hits}/{report.total_requests} ({report.prefix_hit_rate * 100:.1f}%)",
        f"Speculation ON / OFF:      {report.speculation_on_requests} / {report.speculation_off_requests}",
        f"Speculation Toggles:       {report.speculation_toggles}",
        f"Worker Distribution:       {report.worker_counts}",
        "",
        "--- Sample /metrics (Prometheus 0.0.4) ---",
        report.prometheus_metrics.rstrip("\n"),
    ]
    return "\n".join(lines)


def format_comparison(reports: dict[str, BenchmarkReport]) -> str:
    """Render paired simulated policy outcomes without promoting them to measured claims."""
    lines = [
        "=== SIMULATED policy comparison (mock workers; not serving acceptance) ===",
        "policy       requests  p50_ms  p95_ms  p99_ms  spec_on  spec_off  toggles",
    ]
    for policy in ("always_on", "always_off", "hysteresis"):
        report = reports[policy]
        lines.append(
            f"{policy:<12} {report.total_requests:>8}  {report.p50_latency_ms:>6.2f}  "
            f"{report.p95_latency_ms:>6.2f}  {report.p99_latency_ms:>6.2f}  "
            f"{report.speculation_on_requests:>7}  {report.speculation_off_requests:>8}  "
            f"{report.speculation_toggles:>7}"
        )
    return "\n".join(lines)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-policies", action="store_true")
    parser.add_argument("--max-requests", type=int, default=100)
    args = parser.parse_args()
    if args.compare_policies:
        reports = asyncio.run(run_policy_comparison(max_requests=args.max_requests))
        print(format_comparison(reports))
    else:
        report = asyncio.run(run_benchmark(max_requests=args.max_requests))
        print(format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
