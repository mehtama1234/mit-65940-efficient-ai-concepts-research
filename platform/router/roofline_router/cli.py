"""CLI launcher for roofline-router."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

import uvicorn

from roofline_router.proxy import RouterConfig, create_app


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="roofline-router",
        description="OpenAI-compatible reverse proxy with prefix-affinity routing and speculation hysteresis.",
    )
    parser.add_argument(
        "--backends",
        action="append",
        required=True,
        help="Backend OpenAI-compatible worker URLs (comma-separated or repeated).",
    )
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0).")
    parser.add_argument("--port", type=int, default=8080, help="Bind port (default: 8080).")
    parser.add_argument(
        "--low-threshold",
        type=int,
        default=18,
        help="Concurrency threshold at or below which speculation turns ON (default: 18).",
    )
    parser.add_argument(
        "--high-threshold",
        type=int,
        default=24,
        help="Concurrency threshold at or above which speculation turns OFF (default: 24).",
    )
    parser.add_argument(
        "--prefix-chars",
        type=int,
        default=512,
        help="Leading prompt characters hashed for prefix-affinity routing (default: 512).",
    )
    parser.add_argument(
        "--max-worker-inflight",
        type=int,
        default=None,
        help="Optional per-worker in-flight cap before falling back to least-loaded worker.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Upstream request timeout in seconds (default: 60.0).",
    )
    return parser.parse_args(argv)


def _flatten_backends(raw_backends: Sequence[str]) -> list[str]:
    urls: list[str] = []
    for entry in raw_backends:
        for part in entry.split(","):
            cleaned = part.strip().rstrip("/")
            if cleaned:
                urls.append(cleaned)
    return urls


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    backends = _flatten_backends(args.backends)
    if not backends:
        raise SystemExit("error: at least one backend URL must be provided via --backends")

    config = RouterConfig(
        backends=backends,
        low_threshold=args.low_threshold,
        high_threshold=args.high_threshold,
        prefix_chars=args.prefix_chars,
        max_worker_inflight=args.max_worker_inflight,
        timeout_seconds=args.timeout,
    )
    app = create_app(config)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
