"""Bounded OpenAI-compatible streaming load test with explicit metric provenance."""
from __future__ import annotations

import asyncio
import json
import os
import statistics
import time
from collections.abc import Callable

import httpx

from app.services.router_fleet import TIMEOUT, normalize_target

DIURNAL_CURVE = (1, 2, 4, 8, 4, 2, 1)
TRACE = (
    "We are debugging a Python service that times out under concurrent requests.",
    "Here is the failing function. Identify the shared state and propose a minimal fix.",
    "Now write a regression test that reproduces the race without sleeps.",
    "Review the patch for cancellation and retry behavior. Keep the same constraints.",
)


async def run_loadtest(
    target: str,
    *,
    requests_per_level: int = 2,
    max_concurrency: int = 8,
    slo_ttft_ms: float = 500.0,
    slo_tpot_ms: float = 40.0,
    model: str = "default",
    api_key: str | None = None,
    client_factory: Callable[..., httpx.AsyncClient] = httpx.AsyncClient,
) -> dict:
    target = normalize_target(target)
    if not 1 <= requests_per_level <= 100 or not 1 <= max_concurrency <= 32:
        raise ValueError("requests_per_level must be 1..100 and max_concurrency must be 1..32")
    if slo_ttft_ms <= 0 or slo_tpot_ms <= 0:
        raise ValueError("SLO limits must be positive")
    levels = [min(c, max_concurrency) for c in DIURNAL_CURVE]
    planned_requests = sum(levels) * requests_per_level * len(TRACE)
    if planned_requests > 10_000:
        raise ValueError(f"load plan exceeds the 10,000 request safety limit ({planned_requests})")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    observations: list[dict] = []

    async def request_one(conversation: int, turn: int, semaphore: asyncio.Semaphore, history: list[dict]) -> dict:
        async with semaphore:
            prompt = TRACE[(turn - 1) % len(TRACE)]
            messages = [{"role": "system", "content": "You are a careful coding assistant. Explain concrete steps."},
                        *history, {"role": "user", "content": prompt}]
            started = time.perf_counter()
            first_event: float | None = None
            token_times: list[float] = []
            response_text: list[str] = []
            error = None
            try:
                async with client_factory(timeout=TIMEOUT, follow_redirects=False) as client:
                    async with client.stream("POST", f"{target}/v1/chat/completions", headers=headers,
                                             json={"model": model, "messages": messages, "stream": True,
                                                   "max_tokens": 128}) as response:
                        response.raise_for_status()
                        async for line in response.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            raw = line[5:].strip()
                            if raw == "[DONE]":
                                break
                            try:
                                data = json.loads(raw)
                            except json.JSONDecodeError:
                                continue
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            if delta.get("content"):
                                now = time.perf_counter()
                                response_text.append(delta["content"])
                                if first_event is None:
                                    first_event = now
                                token_times.append(now)
            except (httpx.HTTPError, ValueError) as exc:
                error = f"{type(exc).__name__}: {exc}"
            ended = time.perf_counter()
            ttft = (first_event - started) * 1000 if first_event else None
            interchunk = (statistics.mean(b - a for a, b in zip(token_times, token_times[1:])) * 1000
                          if len(token_times) > 1 else None)
            if response_text:
                history.extend([{"role": "user", "content": prompt},
                                {"role": "assistant", "content": "".join(response_text)}])
            return {"conversation": conversation, "turn": turn, "ttft_ms": round(ttft, 3) if ttft is not None else None,
                    "tpot_ms": None,
                    "stream_interchunk_ms": round(interchunk, 3) if interchunk is not None else None,
                    "duration_ms": round((ended - started) * 1000, 3), "error": error}

    conversation_id = 0
    run_started = time.perf_counter()
    for concurrency in levels:
        semaphore = asyncio.Semaphore(concurrency)

        async def run_conversation(convo: int) -> list[dict]:
            history: list[dict] = []
            rows = []
            for turn in range(1, len(TRACE) + 1):
                rows.append(await request_one(convo, turn, semaphore, history))
            return rows

        jobs = []
        for _ in range(concurrency * requests_per_level):
            conversation_id += 1
            jobs.append(run_conversation(conversation_id))
        batch = await asyncio.gather(*jobs)
        observations.extend(row for conversation in batch for row in conversation)
    elapsed_s = max(time.perf_counter() - run_started, 0.001)
    completed = [r for r in observations if r["error"] is None and r["ttft_ms"] is not None]
    ttfts = [r["ttft_ms"] for r in completed]
    tpots = [r["tpot_ms"] for r in completed if r["tpot_ms"] is not None]
    interchunks = [r["stream_interchunk_ms"] for r in completed if r["stream_interchunk_ms"] is not None]
    passed = [r for r in completed if r["ttft_ms"] <= slo_ttft_ms and
              r["tpot_ms"] is not None and r["tpot_ms"] <= slo_tpot_ms]
    return {
        "telemetry_mode": "live_router_http", "claims_allowed": False, "target": target,
        "model": model, "trace_id": "coding_agent_multiturn_v1", "trace_sha256": __import__("hashlib").sha256("\n".join(TRACE).encode()).hexdigest(),
        "concurrency_curve": list(levels), "max_concurrency": max_concurrency,
        "request_count": len(observations), "completed_count": len(completed),
        "error_count": sum(r["error"] is not None for r in observations),
        "ttft_ms": {"available": bool(ttfts), "mean": round(statistics.mean(ttfts), 3) if ttfts else None,
                    "p95": round(sorted(ttfts)[min(len(ttfts)-1, int(len(ttfts)*.95))], 3) if ttfts else None},
        "tpot_ms": {"available": False, "mean": None,
                    "reason": "OpenAI-compatible content chunks may contain multiple tokens; per-token timing is unavailable"},
        "stream_interchunk_ms": {"available": bool(interchunks),
                                 "mean": round(statistics.mean(interchunks), 3) if interchunks else None},
        "goodput": {"available": bool(tpots), "requests_per_s": round(len(passed) / elapsed_s, 3) if tpots else None,
                    "reason": None if tpots else "TPOT is unavailable, so the declared TTFT+TPOT SLO cannot be evaluated"},
        "slo": {"ttft_ms": slo_ttft_ms, "tpot_ms": slo_tpot_ms},
        "observations": observations,
    }
