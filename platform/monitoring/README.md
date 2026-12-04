# RooflineOS observability profile

This profile starts RooflineOS Studio, `roofline-router`, Prometheus, and Grafana. It is intended for a trusted operator on one machine. Every published service port binds to `127.0.0.1`; do not change the bind address or expose the unauthenticated Studio/router APIs to a network until authentication, authorization, and deployment policy are designed.

## Start

Set a Grafana administrator password in the shell or an untracked local `.env` file. Configure `ROOFLINE_ROUTER_BACKENDS` with one or more comma-separated OpenAI-compatible backend base URLs if the router should forward requests. This Compose profile explicitly enables a local-only fixture identity so the local UI and Prometheus scrape can use one local tenant; do not reuse that fixture profile for networked or multi-user deployments. Then run:

```bash
export GRAFANA_ADMIN_PASSWORD='choose-a-local-password'
export ROOFLINE_ROUTER_BACKENDS='http://host.docker.internal:8001'
docker compose -f platform/monitoring/docker-compose.observability.yml --profile observability up --build
```

The Studio is at `http://127.0.0.1:8000`, the router at `http://127.0.0.1:8080`, Prometheus at `http://127.0.0.1:9090`, and Grafana at `http://127.0.0.1:3000`. Grafana's username defaults to `admin`; its password has no default and Compose refuses to start without `GRAFANA_ADMIN_PASSWORD`.

The live-metrics connector accepts only explicitly allowed origins and the `/metrics` path. Its default allowlist is the local Prometheus origin on port 9090. The observability Compose profile overrides this with the internal `http://prometheus:9090` service origin. For another trusted Prometheus endpoint, set `ROOFLINE_PROMETHEUS_ALLOWED_ORIGINS` to comma-separated exact origins, including scheme and port. The connector does not follow redirects and rejects scrapes over 1 MB. Example local request: `http://127.0.0.1:8000/api/v1/serving/live-metrics?prometheus_url=http%3A%2F%2F127.0.0.1%3A9090%2Fmetrics`.

The remote router-fleet status endpoint has its own exact-origin allowlist, `ROOFLINE_ROUTER_FLEET_ALLOWED_ORIGINS`; it defaults to loopback router origins on port 8080 and never follows redirects. The observability Compose profile sets it to the internal `http://roofline-router:8080` service. To inspect other routers, configure comma-separated origins (scheme and port, no paths) in the backend environment. The fleet policy endpoint remains disabled until authenticated approval, canary verification, and rollback controls are implemented. This adapter-level target restriction does not replace network-level egress controls.

In a build environment that inspects TLS with a private CA, pass that trusted CA bundle to BuildKit as a temporary secret so npm and pip keep certificate verification enabled:

```bash
docker buildx build --load --secret id=build_ca,src=/path/to/trusted-ca-bundle.pem \
  -f platform/Dockerfile -t rooflineos-platform:local platform
docker compose -f platform/monitoring/docker-compose.observability.yml --profile observability up -d
```

## Data and metrics

Prometheus scrapes every 15 seconds and retains at most 15 days or 2 GB, whichever limit is reached first. Both policies are explicit in `prometheus.yml` and the Compose arguments. Named volumes retain the SQLite ledger, Prometheus TSDB, and Grafana state across restarts. Set `ROOFLINE_DB_PATH` to change the SQLite file location.

The router exports request count, active concurrency, speculation state/toggles, prefix hits, policy reloads, worker counts, and end-to-end proxy latency. Calibration writes require a signed operator with `telemetry:calibrate`; list, diff, CSV export, and `/metrics` reads require `ledger:read` when reading tenant-owned calibration records. Each calibration row stores its tenant and creating subject. Legacy unowned calibration rows are hidden from reads and exports. Shared simulation rows remain available as shared, non-tenant data.

The Studio exports the latest valid calibration import for the authenticated tenant from `/metrics`. In this local Compose profile, the explicit local fixture supplies the `local-fixture` tenant. Calibration labels include hardware ID, `telemetry_mode=operator_supplied_telemetry`, `source_verification=submitted_bytes_hash_pinned_origin_unverified`, and `claims_allowed=false`. Rejected imports are excluded. The exact source SHA-256 stays in the tenant-filtered receipt and SQLite ledger rather than becoming a Prometheus label, which would create a new time series on every import. Calibration series are absent until a valid import exists for the active tenant.

The provisioned **RooflineOS Observability** dashboard is read-only and labels operator-supplied calibration separately from router observations. Router request latency is proxy end-to-end time; it is not GPU token latency. Calibration values are not authenticated hardware measurements. The dashboard and the run ledger preserve that limit.

## Stop and validate

```bash
docker compose -f platform/monitoring/docker-compose.observability.yml --profile observability config --quiet
docker compose -f platform/monitoring/docker-compose.observability.yml --profile observability down
```

`down` keeps named volumes. Add `-v` only when intentionally deleting the local database, Prometheus history, and Grafana state.

## Roll back an application image

Tag the currently running application image before an upgrade, or retain its immutable registry tag/digest. If the new image fails its health checks, set `ROOFLINE_IMAGE` to the retained image and recreate the services without rebuilding:

```bash
export ROOFLINE_IMAGE='rooflineos-platform:<previous-tag-or-digest>'
docker compose -f platform/monitoring/docker-compose.observability.yml --profile observability up -d --no-build
```

The named data volumes are reused; do not pass `-v` during rollback. Back up the SQLite database before an upgrade and verify schema compatibility before restoring an older application image. This local rollback procedure does not define a remote production rollout or a database downgrade strategy.
