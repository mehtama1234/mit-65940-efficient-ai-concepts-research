# RooflineOS compile-session browser contract — 2026-12-04

This acceptance records the browser authentication boundary for compiling a source-bound MissionSpec into a simulated PlanBundle. It does not claim that an identity provider, gateway issuer, Mission Control composer, or complete Atlas-to-RooflineOS browser journey is deployed.

## Revisions and verification

| Repository | Revision | Scope |
|---|---|---|
| RooflineOS / MIT 6.5940 | `726e0d1716cf6d3449355d16c7e43e1ff2a65f35` | Compile-session endpoint and tests |
| Frontier Signal Atlas | `210843333e69f6a2cc40075294ede8582c640043` | Existing evidence-export session boundary; unchanged by this slice |

The RooflineOS mission compiler test file passed: `pytest -q tests/test_mission_compiler.py` (**17 passed**). The full backend suite passed: `pytest -q` (**89 passed**). The tests verify rejection of anonymous, missing-CSRF, invalid-CSRF, wrong-scope, and cross-origin browser requests, a successful signed `mission:compile` session, and fail-closed behavior when CSRF configuration is absent. Bearer-token compilation remains supported. The production-scope tests confirm that the returned plan stays simulated, unselected, approval-required, and `claims_allowed=false`.

## Upstream session contract

The identity gateway must issue a short-lived RS256 JWT with configured issuer and audience, a non-empty tenant, operator role, and `mission:compile` scope. It sets the token as the `rooflineos_compile_session` cookie with `Secure`, `HttpOnly`, `SameSite=Strict`, and `Path=/api/v1/mission`. RooflineOS does not mint or exchange this cookie.

The deployment configures `ROOFLINEOS_SESSION_ORIGIN` to the exact HTTPS origin and `ROOFLINEOS_COMPILE_CSRF_SECRET` to a random secret with at least 32 UTF-8 bytes. Local/test may use HTTP. The browser obtains a CSRF value from `GET /api/v1/mission/session/csrf` and sends it as `X-CSRF-Token` on `POST /api/v1/mission/compile-contract`, with the exact configured `Origin`. The token is an HMAC bound to the signed session token. Missing configuration, invalid identity, missing scope, wrong origin, and invalid CSRF fail closed.

## Authority and remaining work

The write is limited to appending a tenant-owned simulated PlanBundle. The compiler selects no candidate, sets `approval_required=true`, labels estimates as simulated, and keeps claims disabled. It does not run the candidate, alter a router, deploy software, measure task quality, or authorize production behavior.

No production identity gateway or issuer is configured, and Mission Control has not yet wired Atlas evidence selection, MissionSpec authoring, this compile API, or AgentOS verification into one continuous browser flow. The next proof should exercise that complete flow from fresh sibling checkouts with a real configured issuer and separately verified human identity; until then the cookie is an upstream integration contract only. Target-backed SLO measurement and all five workload-family acceptance gates remain open.
