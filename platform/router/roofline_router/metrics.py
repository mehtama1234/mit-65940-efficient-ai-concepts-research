"""Prometheus text-format (0.0.4) metrics collector for roofline-router."""

from __future__ import annotations

import threading
from collections.abc import Iterable


PROMETHEUS_CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"


def _escape_label_value(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


class RouterMetrics:
    """Thread-safe Prometheus exposition formatter for roofline-router."""

    def __init__(self, backends: Iterable[str] = ()) -> None:
        self._lock = threading.Lock()
        self.requests_total: int = 0
        self.active_concurrency: int = 0
        self.speculation_enabled: int = 1
        self.speculation_toggles_total: int = 0
        self.prefix_cache_hits_total: int = 0
        self.worker_requests_total: dict[str, int] = {b.rstrip("/"): 0 for b in backends}
        self.request_latency_ms_sum: float = 0.0
        self.request_latency_ms_count: int = 0
        self.policy_reloads_total: int = 0

    def record_policy_reload(self) -> None:
        with self._lock:
            self.policy_reloads_total += 1

    def set_live_state(
        self,
        *,
        active_concurrency: int,
        speculation_enabled: bool,
        toggle_count: int,
    ) -> None:
        with self._lock:
            self.active_concurrency = active_concurrency
            self.speculation_enabled = 1 if speculation_enabled else 0
            self.speculation_toggles_total = toggle_count

    def record_request_complete(
        self,
        *,
        worker: str,
        prefix_hit: bool,
        latency_ms: float,
    ) -> None:
        clean_worker = worker.rstrip("/")
        with self._lock:
            self.requests_total += 1
            if prefix_hit:
                self.prefix_cache_hits_total += 1
            self.worker_requests_total[clean_worker] = (
                self.worker_requests_total.get(clean_worker, 0) + 1
            )
            self.request_latency_ms_sum += max(0.0, float(latency_ms))
            self.request_latency_ms_count += 1

    def render_prometheus(self) -> str:
        """Render all metrics in Prometheus text exposition format (0.0.4)."""
        with self._lock:
            requests_total = self.requests_total
            active_concurrency = self.active_concurrency
            speculation_enabled = self.speculation_enabled
            speculation_toggles_total = self.speculation_toggles_total
            prefix_cache_hits_total = self.prefix_cache_hits_total
            worker_counts = dict(self.worker_requests_total)
            latency_sum = self.request_latency_ms_sum
            latency_count = self.request_latency_ms_count
            policy_reloads_total = self.policy_reloads_total

        lines: list[str] = [
            "# HELP roofline_requests_total Total number of proxied chat completion requests.",
            "# TYPE roofline_requests_total counter",
            f"roofline_requests_total {requests_total}",
            "# HELP roofline_active_concurrency Current number of in-flight requests.",
            "# TYPE roofline_active_concurrency gauge",
            f"roofline_active_concurrency {active_concurrency}",
            "# HELP roofline_speculation_enabled Whether speculative decoding is currently enabled (1=on, 0=off).",
            "# TYPE roofline_speculation_enabled gauge",
            f"roofline_speculation_enabled {speculation_enabled}",
            "# HELP roofline_speculation_toggles_total Total number of speculation hysteresis state transitions.",
            "# TYPE roofline_speculation_toggles_total counter",
            f"roofline_speculation_toggles_total {speculation_toggles_total}",
            "# HELP roofline_prefix_cache_hits_total Total requests routed to a worker with a warm matching prefix.",
            "# TYPE roofline_prefix_cache_hits_total counter",
            f"roofline_prefix_cache_hits_total {prefix_cache_hits_total}",
            "# HELP roofline_policy_reloads_total Total zero-downtime policy hot-reloads applied via /admin/policy.",
            "# TYPE roofline_policy_reloads_total counter",
            f"roofline_policy_reloads_total {policy_reloads_total}",
            "# HELP roofline_worker_requests_total Total requests routed to each backend worker.",
            "# TYPE roofline_worker_requests_total counter",
        ]

        for worker in sorted(worker_counts):
            escaped = _escape_label_value(worker)
            lines.append(f'roofline_worker_requests_total{{worker="{escaped}"}} {worker_counts[worker]}')

        lines.extend(
            [
                "# HELP roofline_request_latency_ms_sum Cumulative end-to-end request latency in milliseconds.",
                "# TYPE roofline_request_latency_ms_sum counter",
                f"roofline_request_latency_ms_sum {latency_sum:.3f}",
                "# HELP roofline_request_latency_ms_count Total number of latency observations recorded.",
                "# TYPE roofline_request_latency_ms_count counter",
                f"roofline_request_latency_ms_count {latency_count}",
            ]
        )
        return "\n".join(lines) + "\n"
