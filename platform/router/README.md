# roofline-router

Standalone, pip-installable OpenAI-compatible reverse proxy (`POST /v1/chat/completions`) that combines **prefix-affinity consistent hashing** with **two-threshold roofline speculation hysteresis** and **Prometheus exposition metrics**.

## Why It Exists

During LLM token generation, serving clusters cross between two distinct hardware regimes as concurrent batch size changes:

- **Low concurrency (memory-bandwidth bound):** GPU compute units sit underutilized while waiting on weight reads from HBM. Speculative decoding uses spare FLOPs to verify multiple draft tokens per memory pass.
- **High concurrency (compute bound):** Batched matrix multiplications saturate tensor cores. Extra draft-verification tokens compete for compute and raise tail latency.
- **Multi-turn agent loops:** Repeated system prompts and shared prefixes waste prefill compute when load balancers scatter turns across different workers.

`roofline-router` addresses both mechanisms in a single proxy layer:

1. **Prefix-Affinity Ring (`PrefixAffinityRing`):** Hashes the leading `N` characters of system/prompt messages onto a consistent hash ring so shared-prefix agent turns route to the same backend worker (with least-loaded fallback if a worker reaches its configured in-flight cap).
2. **Speculation Hysteresis (`SpeculationHysteresis`):** Tracks live in-flight concurrency atomically across async requests. Turns speculative decoding **ON** at `concurrency <= 18`, **OFF** at `concurrency >= 24`, and holds state inside the deadband `[19..23]` to prevent rapid oscillation.
3. **Payload & Header Control:** Injects `extra_body.use_speculative_decoding = true` when speculation is ON, strips it when OFF, and attaches `X-Roofline-Speculation`, `X-Roofline-Worker`, and `X-Roofline-Prefix-Hit` headers.

## Installation

Requires Python 3.12+.

```bash
cd platform/router
pip install -e .
```

For development and tests:

```bash
pip install -e ".[dev]"
```

## Usage

Start the reverse proxy in front of one or more OpenAI-compatible inference workers (for example vLLM or SGLang):

```bash
roofline-router \
  --backends http://127.0.0.1:8001,http://127.0.0.1:8002 \
  --host 0.0.0.0 \
  --port 8080 \
  --low-threshold 18 \
  --high-threshold 24 \
  --prefix-chars 512
```

Optional per-worker saturation fallback:

```bash
roofline-router \
  --backends http://127.0.0.1:8001 \
  --backends http://127.0.0.1:8002 \
  --max-worker-inflight 32 \
  --port 8080
```

## HTTP Endpoints

| Endpoint | Method | Description |
| --- | --- | --- |
| `/v1/chat/completions` | `POST` | OpenAI-compatible chat completions proxy with prefix routing and speculation flag control |
| `/health` | `GET` | JSON status with live concurrency, speculation state, thresholds, toggle count, and per-worker in-flight counts |
| `/admin/status` | `GET` | Read-only router policy and status snapshot |
| `/admin/policy` | `POST` | Hot-reload thresholds; requires `Authorization: Bearer <ROOFLINE_ADMIN_TOKEN>` |
| `/metrics` | `GET` | Prometheus text exposition (`text/plain; version=0.0.4; charset=utf-8`) |

Policy changes are disabled when `ROOFLINE_ADMIN_TOKEN` is unset. Keep the token in the router's runtime secret store and pass it only through an authenticated operator control plane; never put it in client-side assets or logs. RooflineOS's remote fleet policy write route is currently held until it can provide authenticated approvals, canary verification, and rollback.

### Response & Upstream Headers

- `X-Roofline-Speculation`: `on` or `off`
- `X-Roofline-Worker`: selected backend worker base URL
- `X-Roofline-Prefix-Hit`: `true` if the chosen worker already observed this prefix hash, else `false`

### Prometheus Metrics

- `roofline_requests_total` (counter)
- `roofline_active_concurrency` (gauge)
- `roofline_speculation_enabled` (gauge, `1` or `0`)
- `roofline_speculation_toggles_total` (counter)
- `roofline_prefix_cache_hits_total` (counter)
- `roofline_worker_requests_total{worker="..."}` (counter)
- `roofline_request_latency_ms_sum` (counter)
- `roofline_request_latency_ms_count` (counter)

## Verification & Benchmark

Run the test suite:

```bash
cd platform/router
pytest -v
```

Run the self-contained in-process diurnal load-test harness (2 mock OpenAI workers + `roofline-router` via ASGI/httpx):

```bash
cd platform/router
python3 -m roofline_router.benchmark
```

Replay the same synthetic request phases against fixed always-on, fixed always-off, and adaptive hysteresis policies:

```bash
cd platform/router
python3 -m roofline_router.benchmark --compare-policies
```

This comparison checks policy wiring and can falsify behavior under the mock worker's declared delay model. It is simulation only: mock latency is not inference telemetry, and this benchmark does not establish task quality, supported hardware, real offered-load goodput, energy, cost, or serving-family acceptance. Production configuration continues to use adaptive hysteresis by default; fixed overrides exist to construct local experimental baselines.

## Package Layout

```text
platform/router/
├── pyproject.toml
├── README.md
├── roofline_router/
│   ├── __init__.py
│   ├── hysteresis.py   # SpeculationHysteresis + PrefixAffinityRing
│   ├── metrics.py      # Prometheus 0.0.4 text exporter
│   ├── proxy.py        # FastAPI + httpx.AsyncClient reverse proxy
│   ├── cli.py          # roofline-router CLI entrypoint
│   └── benchmark.py    # In-process diurnal load-test harness
└── tests/
    └── test_router.py  # Unit, integration, concurrency, and benchmark tests
```
