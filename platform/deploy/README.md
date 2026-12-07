# Unified Dual-Repo Production Deployment (`RooflineOS` + `Frontier Signal Atlas`)

This deployment profile unites **RooflineOS Studio**, **Frontier Signal Atlas + AgentOS**, **`roofline-router`**, **Prometheus**, and **Grafana** behind a single reverse-proxied origin (`http://127.0.0.1:8090` locally, or behind TLS termination in production):

- `/` → RooflineOS Studio + Mission Compiler + Preflight Gate
- `/atlas/*` → Frontier Signal Atlas & AgentOS API
- `/router/*` → `roofline-router` OpenAI-compatible reverse proxy (`/v1/chat/completions`, `/metrics`, `/admin/status`, `/admin/policy`)
- `/grafana/*` → Provisioned Grafana observability dashboards

## Fail-Closed Secret Requirements

Every secret (`POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD`, `PLATFORM_AUTH_ISSUER`, `PLATFORM_AUTH_JWKS_URL`, `ROOFLINEOS_COMPILE_CSRF_SECRET`) is required via environment variables; the Compose file refuses to boot with empty defaults. Run `python3 -m app.cli preflight --family serving` before executing any external acceptance run.
