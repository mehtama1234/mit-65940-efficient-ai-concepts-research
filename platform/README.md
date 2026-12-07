# RooflineOS — Full-Stack Efficient AI Control Plane & Studio

Physics-grounded frontend + backend implementation of the unified platform specified in [`../vision/architecture/`](../vision/architecture/01-system-architecture.md).

## Quickstart (Zero-GPU Local)

```bash
# 1. Backend tests (all 6 MIT 6.5940 physics invariants + hysteresis + API contracts)
cd platform/backend && pytest -v

# 2. Frontend typecheck & production build
cd ../frontend && npm install && npm run typecheck && npm run build

# 3. Run both servers locally (FastAPI :8000 + Vite :5173)
cd .. && chmod +x dev.sh && ./dev.sh

# 4. Run end-to-end Playwright verification (desktop + mobile, light + dark)
python3 platform/e2e/verify_app.py
```

In managed environments where port 8000 is reserved, run the browser suite with free loopback ports, for example `ROOFLINEOS_E2E_API_PORT=18080 ROOFLINEOS_E2E_FRONTEND_PORT=14173 python3 platform/e2e/verify_app.py`.

## Architecture
- **Backend (`platform/backend/`):** FastAPI + Pydantic v2 + SQLite (`app/physics/`, `app/services/regime_controller.py`, `app/routers/*`).
- **Frontend (`platform/frontend/`):** React 18 + TypeScript + Vite (6 live workspaces: Mission Control, ElasticServe SSE, BitSmith QuantOps, TinyForge Edge, ClusterCoPilot, Knowledge Graph).
- **Provenance:** Every API response carries `"telemetry_mode": "simulated_physics_kernel"` and `"claims_allowed": false`.

The `dev.sh` quickstart opts into a single-machine local fixture identity so the signed operator-only planner writes work in the demo. The fixture is fixed to one `local-fixture` principal and is valid only with `PLATFORM_ENVIRONMENT=local`; do not use it on a networked or multi-user deployment. Explicit local/test token verification accepts `PLATFORM_AUTH_PUBLIC_KEY_PEM`, `PLATFORM_AUTH_PUBLIC_KEYS_JSON`, or `PLATFORM_AUTH_JWKS_URL` (HTTPS only, 64 KiB response cap, 3-second total read limit, 32-key cap, no redirects, 30–3600 second in-memory cache). Service subjects also require an exact entry in receiver-specific `PLATFORM_AUTH_SERVICE_POLICIES_JSON`; roles come from that policy and scopes are intersected with the signed token. The JWKS endpoint must be configured by the operator; automatic discovery-document lookup and token exchange are not implemented.

`POST /api/v1/mission/compile-contract` permits signed operator principals with `mission:compile` in production because it only appends an unselected simulated `PlanBundle` with `approval_required=true`; it does not select, execute, or deploy a candidate. Browser use requires an upstream-issued, short-lived `rooflineos_compile_session` cookie with `Secure`, `HttpOnly`, `SameSite=Strict`, and `Path=/api/v1/mission`, plus a configured exact HTTPS `ROOFLINEOS_SESSION_ORIGIN` and random `ROOFLINEOS_COMPILE_CSRF_SECRET` (at least 32 bytes). The browser fetches `/api/v1/mission/session/csrf` and sends `X-CSRF-Token` on compilation. RooflineOS does not issue the session. Other protected writes remain disabled in production unless their route explicitly defines a safe, scoped production policy.
