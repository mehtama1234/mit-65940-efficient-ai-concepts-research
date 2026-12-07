# Signed Task-Evaluation Identity Acceptance

This increment replaces the task-evaluation endpoint's shared bearer secret and caller-supplied principal label with signed subject claims and an explicit route permission. Its scope is limited to RooflineOS task-evaluation execution and report import. It does not establish the broader platform identity, tenant, or production-operation goals.

## Exact source revisions

| Repository | Revision | Ref |
|---|---|---|
| RooflineOS / MIT 6.5940 | `d2d47c45e8f15a79655fdf91252d7f43c60bdac2` | `codex/operator-task-evaluation-import` |
| Frontier Signal Atlas / AgentOS | `fc1fc5659de8a9454edc1fa9feefe2cc537dcee5` | `codex/agentos-fail-fast-plan-verifiers` |

The changes are proposed in [RooflineOS draft PR #1](https://github.com/mehtama1234/mit-65940-efficient-ai-concepts-research/pull/1) and [Atlas draft PR #6](https://github.com/mehtama1234/frontier-signal-atlas/pull/6). Both remain unmerged.

## Enforced boundary

- `/api/v1/mission/contracts/{plan_id}/run-task-evaluation` and `/import-task-evaluation` verify RS256 bearer tokens against `PLATFORM_AUTH_ISSUER`, `PLATFORM_AUTH_AUDIENCE`, and `PLATFORM_AUTH_PUBLIC_KEY_PEM`.
- The runtime profile defaults to `production`; these routes work only in explicit `local` or `test` profiles. Missing identity configuration, production/staging profiles, and unrecognized profiles fail closed.
- Tokens must contain issuer, audience, subject, expiration, tenant ID, scopes, and roles. Both `task-eval:run` scope and `operator` role are required. Forged signatures, wrong issuer/audience, expiry, missing tenant, missing scope/role, anonymous requests, and malformed tokens are rejected.
- The report stores issuer, audience, subject claim, tenant claim, roles, and scopes, but never the token. Idempotency is scoped to subject and tenant. `individual_identity_verified=false` because a signed subject alone does not prove a human identity; `tenant_isolation_enforced=false` because durable plans and runs do not yet have tenant ownership or storage filtering.
- The original verification setup used one configured PEM. RooflineOS now also supports an operator-managed overlapping `kid` key set; see the [key-overlap acceptance record](2026-12-04-rooflineos-auth-key-overlap.md). Remote key discovery, automated rotation, and cross-service identity remain outside this increment. Atlas AgentOS launch/replay/approval routes retain their separate key configuration.
- Target and model identity remain unverified. The target is still an allowlisted deterministic E2E test double; client round-trip latency is not target TTFT/TPOT or hardware telemetry. Receipts remain `hold`, `claims_allowed=false`, and `execution_authorized=false`.

## Fresh-checkout verification

Both repositories were freshly cloned and checked out at the exact revisions above. Validation left both checkouts clean.

- RooflineOS backend: **54 passed**.
- Atlas backend: **81 passed** using an isolated Python virtual environment. One initial invocation used the shared runtime where `python -I -m pytest` could not see user-site packages; the supported isolated environment resolved that harness mismatch without changing Atlas source.
- Cross-repo HTTP journey: **passed**. An anonymous task-evaluation request received HTTP 401. A signed test subject with the required scope/role ran ten synthetic cases (score `0.9`); seven AgentOS verifiers and deterministic replay passed. Atlas independently checked the report; the final receipt remained on hold.
- RooflineOS `scripts/verify_site.py`: **passed** (8 files, no broken links, CDN leaks, or clichés).
- Atlas `scripts/validate_all.py`: **passed** (90/90 trends, 111 signals, 23/23 bet memos, 103 HTML files and internal links).
- GitHub CI for RooflineOS revision `d2d47c4`: Platform run `47259526656`, RooflineOS & Signal-Desk run `47259526719`, and MIT Research & Signal Desk run `47259526642` all passed.
- Source evidence hash observed by E2E: `49a7113dabd49d93838607e5b0325383707d058c2a973cc616b39091c0e3d05b`.

## Next acceptance gates

1. Bind tenant ownership to durable MissionSpec, PlanBundle, ExperimentRun, DecisionReceipt, and artifact records; enforce it in storage and replay/read paths with cross-tenant negative tests.
2. Add signed service identity or validated delegation for AgentOS launch, replay, approval, and each cross-repo hop. Separate `agent:run` from human approval roles and prove separation of duties.
3. Add key discovery/rotation and test overlapping keys, unknown key IDs, deployment startup, and issuer configuration.
4. Keep target identity separate from operator identity and establish it only with an adapter-backed runtime manifest or supported attestation.

Until these gates pass, the platform must not claim tenant isolation, complete role authorization, human approval identity, or production readiness. See the [authorization boundary](../platform-authorization-boundary.md) and [platform north star](../platform-north-star.md).
