# RooflineOS review-bundle browser access — 2026-12-04

This follow-up connects Signal-Desk Mission Control to the tenant-scoped, deterministic review archive from the [contract review bundle acceptance](2026-12-04-contract-review-bundle.md). It is a read-only download flow for an existing persisted PlanBundle ID.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / Mission Control | `0304940eb61565ffc8436d8cacff0f3758f8b408` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `c86de3f29687ee71c6c5a6f5f5ab01f34496528b` | `codex/agentos-fail-fast-plan-verifiers` |

The paired mission journey passed from fresh sibling checkouts of these revisions. It continued through the simulated plan, bounded synthetic task evaluation, seven AgentOS verifiers, replay, and curator decision; the `DecisionReceipt` remained `hold`.

## Browser session boundary

- Mission Control accepts a persisted PlanBundle ID and performs a same-origin GET to `export-review-bundle`. Its download control requires a session-provided `rooflineos_read_session` cookie; the client does not issue, refresh, or store credentials.
- A trusted gateway must set the cookie as host-only, `Secure`, `HttpOnly`, `SameSite=Strict`, with `Path=/api/v1/mission/contracts`. The JWT must verify with RooflineOS's configured issuer, audience, and one configured public-key source, and carry the `operator` role plus `mission:read` scope.
- Production verification is opted in only for this read-only export endpoint. All other routes retain the default production-off gate. The response is `private, no-store` and `Cross-Origin-Resource-Policy: same-origin`.
- GET does not mutate data, so it does not require a CSRF token. SameSite cookie policy, same-origin fetch, and the response resource policy scope browser access.

## Verification

- Backend tests: **2 passed** for repeatable package content, authorization, tenant denial, production cookie acceptance, cache/resource headers, and confirming that the production compile/write route still returns 503.
- `npm run build`: passed.
- `platform/e2e/verify_app.py`: passed on desktop and mobile across all seven workspaces, in light and dark mode. The Mission Control smoke submitted the PlanBundle ID, observed the path-scoped cookie on the same-origin GET, and downloaded the archive fixture. This mocks the HTTP response and does not establish a live identity provider.
- Fresh paired cross-repo journey: passed on the exact revisions above; five simulated plans and ten synthetic cases scored `0.9`. Model hardware identity remained unverified and the receipt stayed on hold.

## Open integration work

No IdP or gateway is configured to issue this cookie, so production browser identity has not been proven. Mission Control retrieves an existing plan by ID but does not yet create the Atlas-evidence-backed MissionSpec and PlanBundle from the UI. The Atlas evidence, contract plan, archive, bounded run, and review journey therefore remain separate application surfaces until that source-aware authoring flow and its trusted session are integrated. This acceptance authorizes no claims, execution, deployment, or production writes.
