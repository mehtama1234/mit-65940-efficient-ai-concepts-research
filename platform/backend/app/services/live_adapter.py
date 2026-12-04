"""Prometheus text-format telemetry scraper with graceful fallback to SimAdapter."""
from __future__ import annotations

import re
import urllib.error
import urllib.request
from typing import Any

from app.services.regime_controller import ControllerState, run_serving_simulation, step_controller


_METRIC_LINE_RE = re.compile(
    r"^(?P<name>[a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(?P<labels>[^}]*)\})?\s+(?P<value>[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?|NaN|\+Inf|-Inf)(?:\s+\d+)?$"
)


def parse_prometheus_text(text: str) -> dict[str, float]:
    """Parse Prometheus exposition text format into aggregated metric name -> float values."""
    sums: dict[str, float] = {}
    counts: dict[str, int] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = _METRIC_LINE_RE.match(line)
        if not match:
            continue
        name = match.group("name")
        val_str = match.group("value")
        try:
            val = float(val_str)
        except ValueError:
            continue
        if val != val:  # NaN guard
            continue
        sums[name] = sums.get(name, 0.0) + val
        counts[name] = counts.get(name, 0) + 1

    # For gauge percentages / ratios, average across labeled series; for counts/throughput, sum.
    out: dict[str, float] = {}
    for name, total in sums.items():
        if name.endswith("_perc") or name.endswith("_ratio") or name.endswith("_seconds"):
            out[name] = total / max(counts[name], 1)
        else:
            out[name] = total
    return out


class SimAdapter:
    """Deterministic simulated live telemetry snapshot when no Prometheus endpoint is reachable."""

    @staticmethod
    def snapshot(hardware_id: str = "h100_sxm_80gb", reason: str = "no_prometheus_url") -> dict[str, Any]:
        sim = run_serving_simulation(hardware_id=hardware_id)
        # Pick peak midday tick for a representative live snapshot
        tick = sim["ticks"][min(6, len(sim["ticks"]) - 1)]
        return {
            "telemetry_mode": "simulated_fallback",
            "claims_allowed": False,
            "fallback_used": True,
            "fallback_reason": reason,
            "source_url": None,
            "hardware_id": hardware_id,
            "metrics": {
                "concurrency": int(tick["concurrency"]),
                "queue_depth": 4,
                "kv_cache_usage_pct": float(tick["hbm_util_pct"]),
                "avg_prompt_len": int(tick["prompt_len"]),
                "ttft_ms": float(tick["regime_aware"]["ttft_ms"]),
                "tpot_ms": float(tick["regime_aware"]["tpot_ms"]),
            },
            "recommended_policy": {
                "speculation_on": bool(tick["speculation_on"]),
                "pd_disaggregated": bool(tick["pd_disaggregated"]),
                "circuit_breaker_tripped": bool(tick["circuit_breaker_tripped"]),
            },
            "raw_metric_count": 0,
        }


class LiveMetricsAdapter:
    """Scrape vLLM / RooflineOS Prometheus metrics and compute regime recommendations."""

    @staticmethod
    def _extract_snapshot(
        parsed: dict[str, float],
        source_url: str,
        hardware_id: str,
    ) -> dict[str, Any]:
        concurrency_val = parsed.get(
            "vllm:num_requests_running",
            parsed.get("roofline_concurrency", parsed.get("num_requests_running", 0.0)),
        )
        concurrency = max(0, int(round(concurrency_val)))
        raw_queue_depth = parsed.get("vllm:num_requests_waiting")
        queue_depth = max(0, int(round(raw_queue_depth))) if raw_queue_depth is not None else None

        raw_kv = parsed.get(
            "vllm:gpu_cache_usage_perc",
            parsed.get("roofline_kv_cache_usage_pct"),
        )
        kv_pct = (
            round(raw_kv * 100.0 if 0.0 < raw_kv <= 1.0 else raw_kv, 2)
            if raw_kv is not None else None
        )

        raw_avg_prompt_len = parsed.get("roofline_avg_prompt_len")
        avg_prompt_len = int(round(raw_avg_prompt_len)) if raw_avg_prompt_len is not None else None
        raw_ttft = parsed.get("vllm:time_to_first_token_seconds")
        raw_tpot = parsed.get("vllm:time_per_output_token_seconds")
        ttft_ms = round(raw_ttft * 1000.0, 2) if raw_ttft is not None else None
        tpot_ms = round(raw_tpot * 1000.0, 2) if raw_tpot is not None else None

        # A control recommendation needs both observed concurrency and prompt length.
        # Never substitute a representative prompt size when the scrape omitted it.
        recommended_policy = None
        if raw_avg_prompt_len is not None:
            state, _ = step_controller(
                ControllerState(speculation_on=True, pd_disaggregated=False, last_pd_switch_s=-999),
                ts_s=0,
                concurrency=concurrency,
                prompt_len=avg_prompt_len,
                hardware_id=hardware_id,
                slo_ttft_ms=500.0,
                num_gpus=8,
            )
            recommended_policy = {
                "speculation_on": state.speculation_on,
                "pd_disaggregated": state.pd_disaggregated,
                "circuit_breaker_tripped": state.circuit_breaker_tripped,
            }

        return {
            "telemetry_mode": "live_prometheus",
            "claims_allowed": False,
            "fallback_used": False,
            "fallback_reason": None,
            "source_url": source_url,
            "hardware_id": hardware_id,
            "metrics": {
                "concurrency": concurrency,
                "queue_depth": queue_depth,
                "kv_cache_usage_pct": kv_pct,
                "avg_prompt_len": avg_prompt_len,
                "ttft_ms": ttft_ms,
                "tpot_ms": tpot_ms,
            },
            "metric_availability": {
                "concurrency": True,
                "queue_depth": "vllm:num_requests_waiting" in parsed,
                "kv_cache_usage_pct": raw_kv is not None,
                "avg_prompt_len": raw_avg_prompt_len is not None,
                "ttft_ms": raw_ttft is not None,
                "tpot_ms": raw_tpot is not None,
            },
            "recommendation_available": recommended_policy is not None,
            "recommended_policy": recommended_policy,
            "raw_metric_count": len(parsed),
        }

    @classmethod
    def fetch(
        cls,
        prometheus_url: str | None = None,
        hardware_id: str = "h100_sxm_80gb",
        timeout_s: float = 1.5,
    ) -> dict[str, Any]:
        if not prometheus_url or not prometheus_url.strip():
            return SimAdapter.snapshot(hardware_id=hardware_id, reason="no_prometheus_url_provided")

        url = prometheus_url.strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            return SimAdapter.snapshot(hardware_id=hardware_id, reason="invalid_url_scheme")

        try:
            req = urllib.request.Request(url, headers={"Accept": "text/plain"})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                body = resp.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            return SimAdapter.snapshot(
                hardware_id=hardware_id,
                reason=f"scrape_failed: {type(exc).__name__}",
            )

        parsed = parse_prometheus_text(body)
        recognized = {
            "vllm:num_requests_running",
            "vllm:gpu_cache_usage_perc",
            "roofline_concurrency",
            "num_requests_running",
        }
        if not (recognized & set(parsed.keys())):
            return SimAdapter.snapshot(
                hardware_id=hardware_id,
                reason="no_recognized_serving_metrics_in_payload",
            )

        return cls._extract_snapshot(parsed=parsed, source_url=url, hardware_id=hardware_id)
