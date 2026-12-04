"""Comprehensive tests for roofline-router."""

from __future__ import annotations

import asyncio
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI, Request

from roofline_router.benchmark import MultiHostASGITransport, run_benchmark, run_policy_comparison
from roofline_router.cli import parse_args
from roofline_router.hysteresis import PrefixAffinityRing, SpeculationHysteresis
from roofline_router.metrics import PROMETHEUS_CONTENT_TYPE
from roofline_router.proxy import RouterConfig, create_app


# ---------------------------------------------------------------------------
# 1. Prefix-Affinity Routing Tests
# ---------------------------------------------------------------------------


def test_prefix_affinity_routes_identical_system_prompts_to_same_worker() -> None:
    backends = ["http://worker-1:8001", "http://worker-2:8002", "http://worker-3:8003"]
    ring = PrefixAffinityRing(backends, prefix_chars=256)

    system_prompt = "You are a GPU kernel profiling assistant analyzing roofline limits."
    first = ring.route(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Turn 1: inspect GEMM arithmetic intensity."},
        ]
    )
    assert first.prefix_hit is False
    assert first.fallback_used is False

    # Subsequent turns with identical system prompt but different user prompts must
    # land on the exact same worker and report prefix_hit=True.
    for turn in range(2, 10):
        decision = ring.route(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Turn {turn}: different user message {turn}."},
            ]
        )
        assert decision.worker == first.worker
        assert decision.prefix_hash == first.prefix_hash
        assert decision.prefix_hit is True
        assert decision.fallback_used is False


def test_prefix_affinity_least_loaded_fallback_when_saturated() -> None:
    backends = ["http://worker-1:8001", "http://worker-2:8002"]
    ring = PrefixAffinityRing(backends, max_worker_inflight=4)

    messages = [{"role": "system", "content": "Shared agent system prompt."}]
    initial = ring.route(messages, worker_inflight={b: 0 for b in backends})
    primary = initial.worker
    other = [b for b in backends if b != primary][0]

    # Saturate primary worker; router must spill over to least-loaded worker.
    saturated_decision = ring.route(messages, worker_inflight={primary: 4, other: 1})
    assert saturated_decision.worker == other
    assert saturated_decision.fallback_used is True


# ---------------------------------------------------------------------------
# 2. Speculation Hysteresis Tests
# ---------------------------------------------------------------------------


def test_hysteresis_thresholds_and_deadband() -> None:
    h = SpeculationHysteresis(low_threshold=18, high_threshold=24, initial_enabled=True)
    assert h.enabled is True
    assert h.toggle_count == 0

    # Stays ON up through the deadband [19..23].
    for c in [0, 10, 18, 19, 20, 21, 22, 23]:
        assert h.update(c) is True
    assert h.toggle_count == 0

    # Flips OFF at >= 24.
    assert h.update(24) is False
    assert h.toggle_count == 1
    assert h.update(30) is False
    assert h.toggle_count == 1

    # Stays OFF inside the deadband [19..23] while draining.
    for c in [23, 22, 21, 20, 19]:
        assert h.update(c) is False
    assert h.toggle_count == 1

    # Flips back ON at <= 18.
    assert h.update(18) is True
    assert h.toggle_count == 2
    assert h.update(12) is True
    assert h.toggle_count == 2


def test_hysteresis_custom_thresholds_validation() -> None:
    h = SpeculationHysteresis(low_threshold=5, high_threshold=10, initial_enabled=False)
    assert h.update(7) is False
    assert h.update(5) is True
    assert h.update(9) is True
    assert h.update(10) is False
    assert h.toggle_count == 2


# ---------------------------------------------------------------------------
# 3. End-to-End Proxy Forwarding, Headers & Prometheus Metrics Tests
# ---------------------------------------------------------------------------


def _make_recording_worker(name: str, delay_s: float = 0.0) -> tuple[FastAPI, list[dict[str, Any]]]:
    app = FastAPI()
    recorded: list[dict[str, Any]] = []

    @app.post("/v1/chat/completions")
    async def completions(request: Request) -> dict[str, Any]:
        body = await request.json()
        recorded.append(
            {
                "body": body,
                "headers": dict(request.headers),
            }
        )
        if delay_s > 0:
            await asyncio.sleep(delay_s)
        return {
            "id": f"cmpl-{name}-{len(recorded)}",
            "object": "chat.completion",
            "model": body.get("model", "test-model"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": f"reply from {name}"},
                    "finish_reason": "stop",
                }
            ],
        }

    return app, recorded


def test_e2e_chat_completions_headers_payload_and_prometheus_metrics() -> None:
    async def _run() -> None:
        w1_url = "http://worker-1"
        w2_url = "http://worker-2"
        w1_app, w1_rec = _make_recording_worker("w1")
        w2_app, w2_rec = _make_recording_worker("w2")

        transport = MultiHostASGITransport({w1_url: w1_app, w2_url: w2_app})
        config = RouterConfig(backends=[w1_url, w2_url], low_threshold=18, high_threshold=24)
        router_app = create_app(config, transport=transport)

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=router_app),
            base_url="http://router",
        ) as client:
            payload_1 = {
                "model": "qwen-7b",
                "messages": [
                    {"role": "system", "content": "You are a deterministic compiler assistant."},
                    {"role": "user", "content": "Explain loop tiling."},
                ],
            }
            r1 = await client.post("/v1/chat/completions", json=payload_1)
            assert r1.status_code == 200
            assert r1.headers["x-roofline-speculation"] == "on"
            assert r1.headers["x-roofline-prefix-hit"] == "false"
            chosen_worker = r1.headers["x-roofline-worker"]
            assert chosen_worker in (w1_url, w2_url)

            # Second request with identical system prompt hits the same worker & prefix cache.
            payload_2 = {
                "model": "qwen-7b",
                "messages": [
                    {"role": "system", "content": "You are a deterministic compiler assistant."},
                    {"role": "user", "content": "Now explain register blocking."},
                ],
            }
            r2 = await client.post("/v1/chat/completions", json=payload_2)
            assert r2.status_code == 200
            assert r2.headers["x-roofline-worker"] == chosen_worker
            assert r2.headers["x-roofline-prefix-hit"] == "true"
            assert r2.headers["x-roofline-speculation"] == "on"

            # Verify upstream received extra_body.use_speculative_decoding == True.
            records = w1_rec if chosen_worker == w1_url else w2_rec
            assert len(records) == 2
            assert records[0]["body"]["extra_body"]["use_speculative_decoding"] is True
            assert records[1]["headers"]["x-roofline-prefix-hit"] == "true"

            # Verify /metrics returns valid Prometheus 0.0.4 text format.
            m = await client.get("/metrics")
            assert m.status_code == 200
            assert m.headers["content-type"].startswith("text/plain; version=0.0.4")
            assert PROMETHEUS_CONTENT_TYPE.startswith("text/plain; version=0.0.4")

            text = m.text
            for required_metric in (
                "roofline_requests_total 2",
                "roofline_active_concurrency 0",
                "roofline_speculation_enabled 1",
                "roofline_prefix_cache_hits_total 1",
                f'roofline_worker_requests_total{{worker="{chosen_worker}"}} 2',
                "roofline_request_latency_ms_count 2",
            ):
                assert required_metric in text, f"Missing {required_metric!r} in:\n{text}"

            assert re.search(r"^roofline_request_latency_ms_sum \d+\.\d+$", text, re.MULTILINE)

            # Verify /health endpoint.
            h = await client.get("/health")
            assert h.status_code == 200
            health_json = h.json()
            assert health_json["status"] == "ok"
            assert health_json["active_concurrency"] == 0
            assert health_json["speculation_enabled"] is True

        await transport.aclose()

    asyncio.run(_run())


def test_concurrent_burst_strips_speculation_flag_and_recovers() -> None:
    async def _run() -> None:
        w1_url = "http://worker-1"
        w2_url = "http://worker-2"
        w1_app, w1_rec = _make_recording_worker("w1", delay_s=0.06)
        w2_app, w2_rec = _make_recording_worker("w2", delay_s=0.06)

        transport = MultiHostASGITransport({w1_url: w1_app, w2_url: w2_app})
        config = RouterConfig(backends=[w1_url, w2_url], low_threshold=18, high_threshold=24)
        router_app = create_app(config, transport=transport)

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=router_app),
            base_url="http://router",
        ) as client:
            # Fire 28 concurrent requests that include an incoming use_speculative_decoding=True
            # so we verify the proxy actively strips it once concurrency >= 24.
            async def send(idx: int) -> httpx.Response:
                return await client.post(
                    "/v1/chat/completions",
                    json={
                        "model": "qwen-7b",
                        "messages": [
                            {"role": "system", "content": f"Prompt group {idx % 2}"},
                            {"role": "user", "content": f"req {idx}"},
                        ],
                        "extra_body": {"use_speculative_decoding": True},
                    },
                )

            responses = await asyncio.gather(*(send(i) for i in range(28)))
            assert all(r.status_code == 200 for r in responses)

            spec_headers = [r.headers["x-roofline-speculation"] for r in responses]
            assert "on" in spec_headers
            assert "off" in spec_headers

            # Confirm at least one upstream request had use_speculative_decoding stripped.
            all_records = w1_rec + w2_rec
            stripped = [
                rec
                for rec in all_records
                if not (
                    isinstance(rec["body"].get("extra_body"), dict)
                    and "use_speculative_decoding" in rec["body"]["extra_body"]
                )
            ]
            assert len(stripped) >= 5

            # After all 28 drain back to 0 (<= 18), speculation must have recovered to ON.
            health = (await client.get("/health")).json()
            assert health["active_concurrency"] == 0
            assert health["speculation_enabled"] is True
            assert health["toggle_count"] >= 2

        await transport.aclose()

    asyncio.run(_run())


# ---------------------------------------------------------------------------
# 4. CLI Argument Parsing & Benchmark Harness Tests
# ---------------------------------------------------------------------------


def test_cli_parse_args() -> None:
    args = parse_args(
        [
            "--backends",
            "http://127.0.0.1:8001,http://127.0.0.1:8002",
            "--port",
            "9090",
            "--low-threshold",
            "16",
            "--high-threshold",
            "22",
        ]
    )
    assert args.port == 9090
    assert args.low_threshold == 16
    assert args.high_threshold == 22
    assert args.backends == ["http://127.0.0.1:8001,http://127.0.0.1:8002"]


def test_benchmark_harness_in_process_and_cli() -> None:
    report = asyncio.run(run_benchmark())
    assert report.total_requests == 72
    assert report.p99_latency_ms > 0.0
    assert report.prefix_hit_rate > 0.9
    assert report.speculation_on_requests > 0
    assert report.speculation_off_requests > 0
    assert report.speculation_toggles >= 2
    assert "roofline_requests_total 72" in report.prometheus_metrics

    with pytest.raises(ValueError, match="exceeding the 71-request ceiling"):
        asyncio.run(run_benchmark(max_requests=71, high_threshold=16))

    router_root = Path(__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, "-m", "roofline_router.benchmark"],
        cwd=str(router_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "roofline-router Diurnal Benchmark (hysteresis)" in proc.stdout
    assert "roofline_requests_total 72" in proc.stdout


def test_policy_comparison_replays_same_workload_for_static_and_adaptive_modes() -> None:
    reports = asyncio.run(run_policy_comparison(max_requests=100))
    assert set(reports) == {"always_on", "always_off", "hysteresis"}
    assert {report.total_requests for report in reports.values()} == {72}
    assert {report.prefix_hits for report in reports.values()} == {69}
    assert reports["always_on"].speculation_on_requests == 72
    assert reports["always_on"].speculation_off_requests == 0
    assert reports["always_off"].speculation_on_requests == 0
    assert reports["always_off"].speculation_off_requests == 72
    assert reports["always_on"].speculation_toggles == 0
    assert reports["always_off"].speculation_toggles == 0
    assert reports["hysteresis"].speculation_on_requests > 0
    assert reports["hysteresis"].speculation_off_requests > 0
    assert reports["hysteresis"].speculation_toggles >= 2


def test_admin_status_and_policy_hot_reload() -> None:
    async def _run() -> None:
        w1_url = "http://worker-1"
        w1_app, _ = _make_recording_worker("w1")
        transport = MultiHostASGITransport({w1_url: w1_app})
        config = RouterConfig(backends=[w1_url], low_threshold=18, high_threshold=24, prefix_chars=512)
        disabled_app = create_app(config, admin_token="")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=disabled_app),
            base_url="http://router",
        ) as disabled_client:
            disabled = await disabled_client.post(
                "/admin/policy",
                json={"low_threshold": 21, "high_threshold": 28, "prefix_chars": 1024},
            )
            assert disabled.status_code == 503
        router_app = create_app(config, transport=transport, admin_token="test-admin-token")

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=router_app),
            base_url="http://router",
        ) as client:
            st = await client.get("/admin/status")
            assert st.status_code == 200
            assert st.json()["thresholds"] == {"low": 18, "high": 24}
            assert st.json()["policy_reloads"] == 0

            # Invalid policy rejected with 422
            bad = await client.post("/admin/policy", json={"low_threshold": 30, "high_threshold": 20})
            assert bad.status_code == 401
            bad = await client.post(
                "/admin/policy",
                json={"low_threshold": 30, "high_threshold": 20},
                headers={"Authorization": "Bearer wrong-token"},
            )
            assert bad.status_code == 401
            bad = await client.post(
                "/admin/policy",
                json={"low_threshold": 30, "high_threshold": 20},
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert bad.status_code == 422

            # Valid hot-reload updates thresholds & prefix_chars atomically and increments Prometheus counter
            ok = await client.post(
                "/admin/policy",
                json={"low_threshold": 21, "high_threshold": 28, "prefix_chars": 1024},
                headers={"Authorization": "Bearer test-admin-token"},
            )
            assert ok.status_code == 200
            data = ok.json()
            assert data["thresholds"] == {"low": 21, "high": 28}
            assert data["prefix_chars"] == 1024
            assert data["policy_reloads"] == 1

            m = await client.get("/metrics")
            assert "roofline_policy_reloads_total 1" in m.text

        await transport.aclose()

    asyncio.run(_run())

