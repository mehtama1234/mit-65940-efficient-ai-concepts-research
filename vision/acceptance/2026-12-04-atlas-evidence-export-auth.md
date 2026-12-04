# Atlas EvidenceBundle export authorization acceptance — 2026-12-04

This acceptance adds an explicit receiver authorization gate to Atlas's read-only EvidenceBundle export. The research corpus served by this route is public and shared, not tenant-owned. The verified token carries a required tenant identity, while the scope and role authorize access to the route.

## Tested repository revisions

| Repository | Revision | Branch |
|---|---|---|
| RooflineOS / MIT 6.5940 | `c4332f686dfa09c1e6c4da446a2b45bb48b0b89a` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AtlasOS + AgentOS | `38295fa9fd9363813dbbeb39ca44bf432e225fa9` | `codex/agentos-fail-fast-plan-verifiers` |

The checks ran from detached clean worktrees under an isolated sibling root.

## Authorization behavior

`GET /api/v1/atlas/contracts/evidence-bundles/{theme_id}` requires a verified bearer token with a non-empty tenant claim, the `atlas:evidence:read` scope, and an `operator`, `agent_service`, `reviewer`, or `atlas_curator` role. Service principals also require the scope in Atlas's receiver-side service policy. The route allows production profile use only after the configured issuer, audience, key source, token signature, and claims verify. The explicit local test fixture remains limited to the local profile.

Tests verify anonymous denial (401), missing-scope denial (403), empty-tenant denial (401), successful scoped read, and fail-closed production behavior when identity verification is not configured (503). The cross-repository E2E obtains the source bundle using a signed `service:rooflineos-e2e` token whose Atlas receiver policy grants the read scope.

## Paired journey and validation

- Clean-pair RooflineOS → Atlas E2E loaded the source-pinned MML packet from the selected Atlas checkout, compiled five simulated candidates, and passed seven AgentOS verifiers with replay.
- Ten cases against a local synthetic target scored `0.9`. The final receipt stayed `hold`; `claims_allowed=false` and `execution_authorized=false`.
- Atlas backend suite: **182 passed**.
- Atlas frontend production build passed.
- Five-surface Atlas Studio E2E passed with zero console, page, or HTTP errors, including the source-bound MissionSpec composer.

## Limits

- Test signing keys and service policies are local fixtures; no external identity provider, JWKS service, workload-token exchange, or human session issuer was configured.
- The browser client has no configured mechanism to attach a production principal to this request. The interactive E2E uses the explicit local fixture; a deployed session gateway or equivalent is still required.
- The scope authorizes access to public source evidence; it does not make evidence tenant-private or independently verify the truth of source claims.
- The target was synthetic. No real model quality, target SLO, hardware identity, or production readiness was established.
