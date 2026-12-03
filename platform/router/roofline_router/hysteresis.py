"""Speculation hysteresis state machine and prefix-affinity consistent hashing ring."""

from __future__ import annotations

import bisect
import hashlib
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RouteDecision:
    """Routing decision produced by PrefixAffinityRing."""

    worker: str
    prefix_hash: str
    prefix_hit: bool
    fallback_used: bool


class SpeculationHysteresis:
    """Two-threshold hysteresis controller for speculative decoding.

    Prevents rapid ON/OFF oscillation near the roofline ridge point by enforcing
    a deadband between ``low_threshold`` and ``high_threshold``:
      - Enables speculation when ``concurrency <= low_threshold`` (default 18).
      - Disables speculation when ``concurrency >= high_threshold`` (default 24).
      - Holds the current state inside ``[low_threshold + 1 .. high_threshold - 1]`` (default [19..23]).
    """

    def __init__(
        self,
        *,
        low_threshold: int = 18,
        high_threshold: int = 24,
        initial_enabled: bool = True,
    ) -> None:
        if low_threshold < 0:
            raise ValueError("low_threshold must be >= 0")
        if high_threshold <= low_threshold:
            raise ValueError("high_threshold must be strictly greater than low_threshold")

        self.low_threshold = low_threshold
        self.high_threshold = high_threshold
        self._enabled = initial_enabled
        self._toggle_count = 0
        self._last_concurrency = 0

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def toggle_count(self) -> int:
        return self._toggle_count

    @property
    def last_concurrency(self) -> int:
        return self._last_concurrency

    def update(self, concurrency: int) -> bool:
        """Update state from live in-flight concurrency and return whether speculation is enabled."""
        if concurrency < 0:
            raise ValueError("concurrency must be >= 0")

        self._last_concurrency = concurrency
        if self._enabled and concurrency >= self.high_threshold:
            self._enabled = False
            self._toggle_count += 1
        elif not self._enabled and concurrency <= self.low_threshold:
            self._enabled = True
            self._toggle_count += 1
        return self._enabled

    def snapshot(self) -> dict[str, Any]:
        return {
            "enabled": self._enabled,
            "low_threshold": self.low_threshold,
            "high_threshold": self.high_threshold,
            "deadband": [self.low_threshold + 1, self.high_threshold - 1],
            "toggle_count": self._toggle_count,
            "last_concurrency": self._last_concurrency,
        }


class PrefixAffinityRing:
    """Consistent-hash ring routing shared-prefix prompts to the same backend worker.

    Hashes the leading ``prefix_chars`` characters of system and prompt messages so
    multi-turn agent loops with identical system prompts land on the worker that
    already holds the warm KV-cache prefix. Falls back to the least-loaded worker
    when ``max_worker_inflight`` is configured and the primary worker is saturated.
    """

    def __init__(
        self,
        backends: Sequence[str],
        *,
        prefix_chars: int = 512,
        virtual_nodes: int = 64,
        max_worker_inflight: int | None = None,
        max_tracked_prefixes: int = 4096,
    ) -> None:
        cleaned = [b.rstrip("/") for b in backends if b and b.strip()]
        if not cleaned:
            raise ValueError("At least one backend URL is required")
        if prefix_chars <= 0:
            raise ValueError("prefix_chars must be > 0")
        if virtual_nodes <= 0:
            raise ValueError("virtual_nodes must be > 0")
        if max_worker_inflight is not None and max_worker_inflight <= 0:
            raise ValueError("max_worker_inflight must be > 0 when set")

        # Preserve order while deduplicating.
        self.backends: list[str] = list(dict.fromkeys(cleaned))
        self.prefix_chars = prefix_chars
        self.virtual_nodes = virtual_nodes
        self.max_worker_inflight = max_worker_inflight
        self.max_tracked_prefixes = max_tracked_prefixes

        self._ring_keys: list[int] = []
        self._ring_nodes: list[str] = []
        self._build_ring()

        # Per-worker bounded LRU of recently routed prefix hashes.
        self._worker_prefixes: dict[str, OrderedDict[str, None]] = {
            backend: OrderedDict() for backend in self.backends
        }

    def _build_ring(self) -> None:
        entries: list[tuple[int, str]] = []
        for backend in self.backends:
            for idx in range(self.virtual_nodes):
                key = self._hash_to_int(f"{backend}#vn{idx}")
                entries.append((key, backend))
        entries.sort(key=lambda item: item[0])
        self._ring_keys = [k for k, _ in entries]
        self._ring_nodes = [w for _, w in entries]

    @staticmethod
    def _hash_to_int(text: str) -> int:
        digest = hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest()
        return int.from_bytes(digest, byteorder="big", signed=False)

    @staticmethod
    def _extract_content_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif isinstance(block, Mapping):
                    text_val = block.get("text")
                    if isinstance(text_val, str):
                        parts.append(text_val)
            return "\n".join(parts)
        return ""

    def extract_prefix(self, messages: Sequence[Mapping[str, Any]] | None) -> str:
        """Extract a deterministic prefix string from OpenAI chat messages.

        Prioritizes system/developer messages first, then leading user/prompt text,
        truncated to ``self.prefix_chars`` characters.
        """
        if not messages:
            return ""

        system_parts: list[str] = []
        other_parts: list[str] = []
        for msg in messages:
            if not isinstance(msg, Mapping):
                continue
            role = str(msg.get("role", "")).strip().lower()
            text = self._extract_content_text(msg.get("content", "")).strip()
            if not text:
                continue
            if role in ("system", "developer"):
                system_parts.append(f"{role}:{text}")
            else:
                other_parts.append(f"{role}:{text}")

        # Anchor on system/developer prompt when present so multi-turn agent loops
        # with the same system prompt always land on the same warm KV-cache worker.
        if system_parts:
            return "\n".join(system_parts)[: self.prefix_chars]
        return "\n".join(other_parts)[: self.prefix_chars]

    def prefix_hash(self, messages: Sequence[Mapping[str, Any]] | None) -> str:
        """Return a stable hex digest for the extracted message prefix."""
        prefix = self.extract_prefix(messages)
        return hashlib.sha256(prefix.encode("utf-8")).hexdigest()[:16]

    def _primary_worker(self, key_hex: str) -> str:
        target = self._hash_to_int(key_hex)
        pos = bisect.bisect_left(self._ring_keys, target)
        if pos == len(self._ring_keys):
            pos = 0
        return self._ring_nodes[pos]

    def _record_prefix(self, worker: str, key_hex: str) -> bool:
        """Record prefix on worker and return True if it was already warm on this worker."""
        cache = self._worker_prefixes[worker]
        hit = key_hex in cache
        if hit:
            cache.move_to_end(key_hex)
        else:
            cache[key_hex] = None
            if len(cache) > self.max_tracked_prefixes:
                cache.popitem(last=False)
        return hit

    def route(
        self,
        messages: Sequence[Mapping[str, Any]] | None,
        worker_inflight: Mapping[str, int] | None = None,
    ) -> RouteDecision:
        """Select a worker for the given chat messages, applying least-loaded fallback if saturated."""
        key_hex = self.prefix_hash(messages)
        primary = self._primary_worker(key_hex)
        chosen = primary
        fallback_used = False

        if (
            self.max_worker_inflight is not None
            and worker_inflight is not None
            and worker_inflight.get(primary, 0) >= self.max_worker_inflight
        ):
            # Pick least-loaded backend; preserve deterministic tie-break by backend order.
            least_loaded = min(
                self.backends,
                key=lambda b: (worker_inflight.get(b, 0), self.backends.index(b)),
            )
            if least_loaded != primary:
                chosen = least_loaded
                fallback_used = True

        prefix_hit = self._record_prefix(chosen, key_hex)
        return RouteDecision(
            worker=chosen,
            prefix_hash=key_hex,
            prefix_hit=prefix_hit,
            fallback_used=fallback_used,
        )
