# Production Onboarding & External Acceptance Runbook

This runbook explains how an engineering team moves **RooflineOS** (`mit-65940-efficient-ai-concepts-research`) and **Frontier Signal Atlas** (`frontier-signal-atlas`) from the verified local/sandbox baseline to an externally governed, hardware-backed acceptance run.

## 1. Run the Executable Preflight Gate First

Never guess which governance or hardware prerequisites are missing. Run the preflight gate from the terminal or inside **Mission Control → Production Acceptance Preflight Gate**:

```bash
cd platform/backend
python3 -m app.cli preflight \
  --family serving \
  --target https://serving.internal.example \
  --workload-ref trace:prod-coding-agent-2026-q4-sha256-... \
  --operator user:alice@org.example \
  --reviewer user:bob@org.example \
  --rollback-ref runbook:router-rollback-v1
```

Exit codes:
- `0` — `READY_FOR_EXTERNAL_ACCEPTANCE_RUN` (all shared governance + family prerequisites satisfied)
- `2` — `BLOCKED_FOR_PRODUCTION_ACCEPTANCE` (one or more blockers remain; remediation steps are printed and logged with a SHA-256 receipt in SQLite)

## 2. Provision Shared Governance Controls

Set these environment variables via your secret manager (never commit secrets to Git):

| Control | Required Environment Variables |
|---|---|
| External Identity Provider (fail-closed) | `PLATFORM_ENVIRONMENT=production`, `PLATFORM_AUTH_LOCAL_FIXTURE=false`, `PLATFORM_AUTH_ISSUER=https://idp.org.example`, `PLATFORM_AUTH_AUDIENCE=rooflineos-prod`, `PLATFORM_AUTH_JWKS_URL=https://idp.org.example/.well-known/jwks.json` |
| Governed Report Signing | `ROOFLINEOS_REPORT_ISSUER=https://reports.org.example`, `ROOFLINEOS_REPORT_SIGNING_KEY_PEM` (or rotated `ROOFLINEOS_REPORT_SIGNING_KEYS_JSON`) |
| Browser Session & CSRF Boundary | `ROOFLINEOS_SESSION_ORIGIN=https://studio.org.example`, `ROOFLINEOS_COMPILE_CSRF_SECRET` (>= 32 random chars) |
| Target Egress Allowlist (Serving) | `ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS=https://serving.internal.example` |
| Independent Human Reviewer | Assign a real reviewer principal distinct from the operator before any Meaning Review decision or claim promotion. |

## 3. Launch the Provisioned Stack

```bash
# RooflineOS Studio + roofline-router + Prometheus + Grafana
cd platform
docker compose -f docker-compose.yml -f monitoring/docker-compose.observability.yml up --build

# Frontier Signal Atlas + AgentOS + Postgres + Redis + Isolated Lab Worker
cd ../../frontier-signal-atlas/platform
make init-local   # For local testing only; use secret manager in shared/production deployments
make dev-docker
```

## 4. Execute & Record a Family Acceptance Run

1. Confirm `python3 -m app.cli preflight --family <family> ...` exits `0`.
2. Export the source-pinned `EvidenceBundle` from Atlas and compile the family `MissionSpec` (`rooflineos.<family>.v1`) in RooflineOS Mission Control.
3. Run the matched baseline vs. candidate workload on the named target hardware and import the signed measurement receipt into RooflineOS and Atlas AgentOS.
4. Complete independent human Meaning Review in Atlas Studio (`draft_awaiting_meaning_review` → `Accept / Revise / Reject`).
5. Archive the revision-pinned acceptance record under `vision/acceptance/` and update `vision/acceptance/platform-family-acceptance-matrix.md`.
